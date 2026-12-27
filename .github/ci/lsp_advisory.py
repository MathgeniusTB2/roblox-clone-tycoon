"""Compare pinned Luau LSP default-format diagnostics across exact revisions."""
from collections import Counter
from dataclasses import dataclass
from difflib import SequenceMatcher
from pathlib import Path, PurePosixPath
import argparse
import hashlib
import json
import os
import re
import selectors
import signal
import subprocess
import sys
import time

# Luau LSP 1.71.0 default formatter preserves real exit status and multiline
# diagnostic details. The "plain" formatter returns zero even for TypeErrors.
HEADER = re.compile(
    r"^(?P<path>.+?\.luau?)(?: \[(?P<instance>[^\]\n]+)\])?"
    r"\((?P<line>\d+),(?P<column>\d+)\): (?P<kind>[A-Za-z][A-Za-z0-9]*): (?P<message>.*)$"
)
DEFINITIONS = "[INFO] Loading definitions file: @roblox - "
WATCH_NOTICE = "[WARN] client does not allow didChangeWatchedFiles registration - automatic updating on sourcemap changes disabled"
# Pinned formatter prints type details in these forms; reject other output so
# a crash, invalid invocation, missing definitions, or format drift cannot be
# accidentally swallowed as unchanged analyzer debt.
CONTINUATION = re.compile(
    r"^(?:\t| {2,}|\x60|but got(?:\s|$)|this is because(?:\s|$)|"
    r"the reduced type(?:\s|$)|Expected (?:the indexer|property)(?:\s|$)|"
    r"and at most:|but these types(?:\s|$)|the return values(?:\s|$))"
)
MAX_LOG_BYTES = 32 * 1024 * 1024
MAX_DIAGNOSTICS = 100_000
MAX_SOURCE_BYTES = 2 * 1024 * 1024
MAX_SOURCE_TOTAL = 32 * 1024 * 1024
MAX_SOURCE_LINES = 12_000


class InvalidAnalysis(ValueError):
    pass


def relative_source(raw: str, root: Path):
    root_name = root.absolute().as_posix().rstrip("/")
    if raw.startswith(root_name + "/"):
        raw = raw[len(root_name) + 1:]
    path = PurePosixPath(raw)
    if path.is_absolute() or ".." in path.parts or not path.parts or path.parts[0] != "src":
        raise InvalidAnalysis(f"diagnostic path outside source scope: {raw[:200]!r}")
    return path.as_posix()


def complex_type(value: str):
    # In 1.71.0 the solver emits unstable tNN names, graph traversal order and
    # truncated representations. Do not normalize ordinary simple types.
    return ("*TRUNCATED*" in value or re.search(r"\bwhere t\d+ =", value)
            or (re.search(r"\bt\d+\b", value) and ("{" in value or "(" in value)))


def stable_message(message: str):
    """Normalize only known unstable type-display fields, not error concepts."""
    if not complex_type(message):
        return message
    patterns = (
        (re.compile(r"^Expected this to be '(.*)', but got '(.*)'(?:;.*)?$", re.S), "expected"),
        (re.compile(r"^Expected this to be\n\t'(.*?)'\nbut got\n\t'(.*?)'(?=;|\n|$)", re.S), "expected"),
        (re.compile(r"^Property (.*?) of type '(.*)' is read-only$", re.S), "readonly"),
        (re.compile(r"^Type '(.*)' does not have key '(.*?)'$", re.S), "missing_key"),
    )
    def typ(text):
        return "<inferred-type-graph>" if complex_type(text) else text
    for pattern, family in patterns:
        found = pattern.match(message)
        if found:
            parts = found.groups()
            if family == "expected":
                expected, actual = parts
                if complex_type(expected) or complex_type(actual):
                    return f"Expected this to be '{typ(expected)}', but got '{typ(actual)}'"
            if family == "readonly" and complex_type(parts[1]):
                return f"Property {parts[0]} of type '<inferred-type-graph>' is read-only"
            if family == "missing_key" and complex_type(parts[0]):
                return f"Type '<inferred-type-graph>' does not have key '{parts[1]}'"
    match = re.match(r"^(No valid instantiation could be inferred for generic type parameter [A-Za-z0-9_]+)\. It was expected to be at least:", message)
    if match and "*TRUNCATED*" in message:
        return match.group(1) + ". <inferred-type-graph>"
    return message


@dataclass
class Analysis:
    counts: Counter
    sources: dict[str, list[str]]


def parse_log(data: str, root: Path, rc: int) -> Analysis:
    if not data.endswith("\n"):
        raise InvalidAnalysis("analyzer log lacks final newline")
    if rc not in (0, 1):
        raise InvalidAnalysis(f"analyzer execution failed (exit {rc}); not a debt comparison")
    counts = Counter()
    current = None
    detail = []
    definitions = 0
    total = 0
    source_cache = {}
    source_total = 0
    root_prefix = root.absolute().as_posix().rstrip("/") + "/"

    def finish():
        nonlocal current, detail, total
        if current is not None:
            counts[current + (stable_message("\n".join(detail).replace(root_prefix, "")),)] += 1
            total += 1
            if total > MAX_DIAGNOSTICS:
                raise InvalidAnalysis("diagnostic count exceeds bound")
        current = None
        detail = []

    for raw in data.splitlines():
        line = raw.rstrip()
        if not line:
            # A blank separator is not a semantic part of this formatter.
            continue
        match = HEADER.fullmatch(line)
        if match:
            finish()
            kind = match["kind"]
            # Syntax errors indicate broken source, not tolerated type debt.
            if kind == "SyntaxError":
                raise InvalidAnalysis("analyzer reported a syntax error")
            path = relative_source(match["path"], root)
            # Anchor to actual source text and column, not a volatile line
            # number. A different failing source expression at another line
            # does not silently consume an old error with identical text.
            if path not in source_cache:
                file = root / path
                try:
                    if not file.is_file() or not file.resolve().is_relative_to(root.resolve()):
                        raise InvalidAnalysis("source diagnostic is not a regular in-scope file")
                    with file.open("rb") as f:
                        source = f.read(MAX_SOURCE_BYTES + 1)
                    source_total += len(source)
                    if len(source) > MAX_SOURCE_BYTES or source_total > MAX_SOURCE_TOTAL:
                        raise InvalidAnalysis("diagnostic source exceeds size bound")
                    source_cache[path] = source.decode("utf-8").splitlines()
                    if len(source_cache[path]) > MAX_SOURCE_LINES:
                        raise InvalidAnalysis("source line count exceeds bound")
                except (OSError, UnicodeDecodeError) as exc:
                    raise InvalidAnalysis("could not read diagnostic source anchor") from exc
            row = int(match["line"])
            if not 1 <= row <= len(source_cache[path]):
                raise InvalidAnalysis("diagnostic row outside source")
            anchor = source_cache[path][row - 1].rstrip()
            current = (path, match["instance"] or "", kind, row, int(match["column"]), anchor)
            detail = [match["message"]]
        elif line.startswith(DEFINITIONS) and current is None and definitions == 0:
            if not line[len(DEFINITIONS):]:
                raise InvalidAnalysis("definitions path missing")
            definitions += 1
        elif line == WATCH_NOTICE and current is None:
            continue
        elif current is not None and current[2] == "TypeError" and CONTINUATION.match(line):
            detail.append(line)
        else:
            raise InvalidAnalysis(f"unexpected analyzer output: {line[:200]!r}")
    finish()
    if definitions != 1:
        raise InvalidAnalysis("expected pinned Roblox definitions startup receipt")
    errors = sum(n for key, n in counts.items() if key[2] == "TypeError")
    # Default formatter returns 1 for type failures, 0 for a clean check or
    # lint alone; any other combination indicates unexpected tool behavior.
    if rc == 1 and errors == 0:
        raise InvalidAnalysis("nonzero analyzer status without TypeError diagnostics")
    if rc == 0 and errors:
        raise InvalidAnalysis("zero analyzer status despite TypeError diagnostics")
    return Analysis(counts, source_cache)


def capture(log: Path, receipt: Path, limit: int, command: list[str]):
    """Record merged child output to EOF, exact status and a hash-bound receipt.

    This proves the capture did not lose or mutate bytes. It cannot prove a
    hypothetical defective analyzer emitted every diagnostic before its own
    successful/diagnostic exit; pinned analyzer semantics remain the trust root.
    """
    digest = hashlib.sha256()
    total = 0
    final_byte = b""
    eof = False
    rc = None
    failure = None
    proc = None
    deadline = time.monotonic() + limit
    # Exclusive creation protects against accidental reuse of a stale receipt.
    try:
        with log.open("xb") as output:
            try:
                proc = subprocess.Popen(command, stdout=subprocess.PIPE,
                                        stderr=subprocess.STDOUT, start_new_session=True)
                with selectors.DefaultSelector() as selector:
                    selector.register(proc.stdout, selectors.EVENT_READ)
                    while True:
                        remaining = deadline - time.monotonic()
                        if remaining <= 0 or not selector.select(remaining):
                            failure = "capture_timeout"
                            break
                        chunk = os.read(proc.stdout.fileno(), 65536)
                        if not chunk:
                            eof = True
                            break
                        remaining_bytes = MAX_LOG_BYTES - total
                        keep = chunk[:remaining_bytes]
                        if keep:
                            wrote = output.write(keep)
                            if wrote != len(keep):
                                raise OSError("short analyzer log write")
                            digest.update(keep)
                            total += len(keep)
                            final_byte = keep[-1:]
                        if len(keep) != len(chunk):
                            failure = "capture_size_limit"
                            break
                if failure is None:
                    remaining = deadline - time.monotonic()
                    if remaining <= 0:
                        failure = "capture_timeout"
                    else:
                        try:
                            rc = proc.wait(timeout=remaining)
                        except subprocess.TimeoutExpired:
                            failure = "capture_timeout"
            except OSError:
                failure = "capture_io_or_spawn_error"
            finally:
                if proc is not None:
                    if failure is not None or proc.poll() is None:
                        # Kill the private analysis process group, including any
                        # child retaining the output pipe. Never wait unbounded.
                        try:
                            os.killpg(proc.pid, signal.SIGKILL)
                        except ProcessLookupError:
                            pass
                        try:
                            proc.wait(timeout=5)
                        except subprocess.TimeoutExpired:
                            failure = "capture_cleanup_timeout"
                    if proc.stdout is not None:
                        proc.stdout.close()
                output.flush()
                os.fsync(output.fileno())
    except OSError:
        failure = "capture_io_error"
    complete = failure is None and eof and rc is not None
    record = {
        "schema": 1, "cwd": str(Path.cwd().resolve()),
        "complete": complete, "eof": eof, "returncode": rc,
        "size_bytes": total, "sha256": digest.hexdigest(),
        "final_newline": final_byte == b"\n", "failure": failure,
    }
    with receipt.open("x", encoding="utf-8") as f:
        json.dump(record, f, sort_keys=True)
        f.write("\n")
        f.flush()
        os.fsync(f.fileno())
    if not complete:
        print(f"Analyzer capture failed: {failure}", file=sys.stderr)
    return 0 if complete else 1


def read_capture(path: Path, receipt: Path, root: Path):
    try:
        with receipt.open("rb") as f:
            raw = f.read(4097)
        if len(raw) > 4096:
            raise InvalidAnalysis("analyzer receipt exceeded bound")
        record = json.loads(raw)
        if (not isinstance(record, dict) or record.get("schema") != 1
                or record.get("cwd") != str(root.resolve())
                or record.get("complete") is not True or record.get("eof") is not True
                or record.get("failure") is not None
                or type(record.get("returncode")) is not int
                or type(record.get("size_bytes")) is not int
                or record.get("final_newline") is not True):
            raise InvalidAnalysis("incomplete or malformed analyzer capture receipt")
        with path.open("rb") as f:
            data = f.read(MAX_LOG_BYTES + 1)
        if (len(data) > MAX_LOG_BYTES or len(data) != record["size_bytes"]
                or hashlib.sha256(data).hexdigest() != record.get("sha256")
                or not data.endswith(b"\n")):
            raise InvalidAnalysis("analyzer log does not match complete capture receipt")
        return data.decode("utf-8"), record["returncode"]
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise InvalidAnalysis("invalid analyzer output or receipt") from exc


def unchanged_rows(old_lines, new_lines, wanted_rows):
    """Match diagnostic occurrences to unchanged lines, fail closed on ambiguity.

    A multiset of identical source line text erases occurrence identity. Instead,
    align whole file sequences. For a changed file, require each matched row
    to sit in a unique unchanged context window in both snapshots, not an
    arbitrary match between duplicated lines or blocks. Exact same bytes use
    the same row identity. Bounds come from parse_log's source limits.
    """
    if old_lines == new_lines:
        return {row: row for row in wanted_rows}
    mapping = {}
    # autojunk avoids quadratic expansion for very common repeated lines;
    # conservatively unmatched diagnostics are reported as new.
    blocks = SequenceMatcher(None, old_lines, new_lines, autojunk=True).get_matching_blocks()
    old_windows = {}
    new_windows = {}

    def unique_window(lines, memo, length, offset):
        if length not in memo:
            memo[length] = Counter(tuple(lines[i:i + length]) for i in range(len(lines) - length + 1))
        return memo[length][tuple(lines[offset:offset + length])] == 1

    wanted = set(wanted_rows)
    for block in blocks:
        for index in range(block.size):
            old_row = block.a + index + 1
            if old_row not in wanted:
                continue
            # A neighboring unchanged line is mandatory; a diagnostic text
            # line alone may be copied to another function. Use a bounded
            # context on either side, lengthening only if duplicated.
            accepted = False
            for length in (2, 3, 5, 9, 17):
                if length > block.size:
                    continue
                first = max(0, index - length + 1)
                last = min(index, block.size - length)
                for start in range(first, last + 1):
                    if (unique_window(old_lines, old_windows, length, block.a + start)
                            and unique_window(new_lines, new_windows, length, block.b + start)):
                        mapping[old_row] = block.b + index + 1
                        accepted = True
                        break
                if accepted:
                    break
    return mapping


def report(old: Analysis, new: Analysis):
    rows_by_path = {}
    for key in old.counts:
        rows_by_path.setdefault(key[0], set()).add(key[3])
    maps = {
        path: unchanged_rows(old.sources[path], new.sources[path], rows)
        for path, rows in rows_by_path.items() if path in new.sources
    }
    # Re-key baseline diagnostics by their matched candidate row. Unmatched
    # rows cannot consume candidate debt; retain old locations for removals.
    mapped = Counter()
    unmapped = Counter()
    for key, n in old.counts.items():
        row = maps.get(key[0], {}).get(key[3])
        if row is None:
            unmapped[key] += n
        else:
            mapped[key[:3] + (row,) + key[4:]] += n
    return new.counts - mapped, unmapped + (mapped - new.counts)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for side in ("baseline", "candidate"):
        p.add_argument(f"--{side}-log", type=Path, required=True)
        p.add_argument(f"--{side}-root", type=Path, required=True)
        p.add_argument(f"--{side}-receipt", type=Path, required=True)
        p.add_argument(f"--{side}-sha", required=True)
    p.add_argument("--summary", type=Path, required=True)
    a = p.parse_args()
    if not all(re.fullmatch(r"[0-9a-f]{40}", r) for r in (a.baseline_sha, a.candidate_sha)):
        p.error("expected exact 40-character Git commit IDs")
    lines = [
        "## Luau LSP differential advisory (not a required merge check)",
        f"- Baseline: `{a.baseline_sha}`",
        f"- Candidate: `{a.candidate_sha}`",
    ]
    rc = 1
    try:
        old_data, old_rc = read_capture(a.baseline_log, a.baseline_receipt, a.baseline_root)
        new_data, new_rc = read_capture(a.candidate_log, a.candidate_receipt, a.candidate_root)
        lines.append(f"- Complete output capture verified to EOF; analyzer exits: baseline {old_rc}, candidate {new_rc}.")
        old = parse_log(old_data, a.baseline_root, old_rc)
        new = parse_log(new_data, a.candidate_root, new_rc)
        added, removed = report(old, new)
        lines += [
            f"- Baseline diagnostics: {sum(old.counts.values())}",
            f"- Candidate diagnostics: {sum(new.counts.values())}",
            f"- New or changed diagnostic occurrences: {sum(added.values())}",
            f"- Removed diagnostic occurrences: {sum(removed.values())}",
            "- Identity: unique occurrence mapping across unchanged source lines, column and diagnostic concept; unstable solver-generated type graph displays are normalized. Full raw logs show exact messages.",
        ]
        if added:
            lines.append("- Result: **FAILED, newly introduced/changed diagnostics.**")
            # Full raw logs are already visible. Report identified entries without
            # emitting untrusted analyzer content as GitHub workflow commands.
            print("New/changed diagnostic occurrences (path, kind, count):")
            for (path, _instance, kind, row, _column, _anchor, message), n in sorted(added.items()):
                print(f"  {path}:{row}: {kind} x{n}: {message.splitlines()[0][:300]}")
        elif new.counts:
            lines.append("- Result: **No new diagnostics; existing debt remains. This is not a clean type check.**")
            rc = 0
        else:
            lines.append("- Result: **Clean type check, no analyzer diagnostics.**")
            rc = 0
    except (InvalidAnalysis, OSError) as exc:
        lines.append("- Result: **FAILED, analyzer execution/output could not be verified.**")
        print(f"Analyzer verification error: {exc}", file=sys.stderr)
    finally:
        with a.summary.open("a", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
    return rc


def capture_main():
    p = argparse.ArgumentParser(description="Capture analyzer output safely")
    p.add_argument("--log", type=Path, required=True)
    p.add_argument("--receipt", type=Path, required=True)
    p.add_argument("--timeout", type=int, required=True)
    p.add_argument("command", nargs=argparse.REMAINDER)
    a = p.parse_args(sys.argv[2:])
    if not 1 <= a.timeout <= 180 or len(a.command) < 2 or a.command[0] != "--":
        p.error("expected --timeout 1..180 and -- analyzer arguments")
    return capture(a.log, a.receipt, a.timeout, a.command[1:])


if __name__ == "__main__":
    sys.exit(capture_main() if len(sys.argv) > 1 and sys.argv[1] == "capture" else main())
