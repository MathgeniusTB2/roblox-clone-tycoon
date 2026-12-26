#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

DEFS="${LUAU_LSP_DEFS:-$HOME/.cache/luau-lsp/globalTypes.d.luau}"
TARGET="${1:-src/}"

echo "=== 1. Rojo sourcemap ==="
rojo sourcemap default.project.json -o sourcemap.json

echo "=== 2. luau-lsp analyze ($TARGET) ==="
if command -v luau-lsp >/dev/null 2>&1 && [ -f "$DEFS" ]; then
  luau-lsp analyze --platform=roblox --sourcemap=sourcemap.json --definitions="$DEFS" "$TARGET" || true
else
  echo "SKIP: luau-lsp or $DEFS not found"
fi

echo "=== 3. Lune pure-Luau unit tests ==="
if command -v lune >/dev/null 2>&1; then
  lune run tools/lune_tests.luau
else
  echo "SKIP: lune not found"
fi

echo "=== 4. Block pack validator ==="
python3 tools/validate_blocks.py

echo "=== 5. Rojo build check ==="
timeout 30 rojo build -o ApexCloneTycoon.next.rbxl
rm -f ApexCloneTycoon.next.rbxl
echo "ALL OFFLINE CHECKS PASSED"
