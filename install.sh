#!/usr/bin/env bash
set -euo pipefail
HERE="$(cd -- "$(dirname -- "$0")" && pwd)"
COMFY="${1:-/root/ComfyUI}"
SRC="${2:-$COMFY/custom_nodes/MiniMax-H3-Seesee-Director}"
REV=90325669a6f447855b75a4da2a6b01e127b62e31
URL=https://github.com/seesee75-commits/ComfyUI-MiniMaxH3-Director.git
DEST="$COMFY/custom_nodes/Irving_H3_Director"
[[ -f "$COMFY/main.py" && -d "$COMFY/custom_nodes" ]] || { echo "Not a ComfyUI directory: $COMFY" >&2; exit 1; }
[[ ! -e "$DEST" ]] || { echo "Destination exists: $DEST. Move that directory outside custom_nodes before reinstalling." >&2; exit 1; }
TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT
mkdir "$TMP/upstream"
if git -C "$SRC" cat-file -e "$REV^{commit}" 2>/dev/null; then
  git -C "$SRC" archive "$REV" | tar -xf - -C "$TMP/upstream"
else
  git init -q "$TMP/repo"
  git -C "$TMP/repo" remote add origin "$URL"
  git -C "$TMP/repo" fetch --depth=1 origin "$REV"
  git -C "$TMP/repo" archive "$REV" | tar -xf - -C "$TMP/upstream"
fi
python3 "$HERE/build_fork.py" "$TMP/upstream" "$TMP/Irving_H3_Director"
python3 "$HERE/verify_installed.py" "$TMP/Irving_H3_Director"
mkdir -p "$TMP/Irving_H3_Director/irving_build_sources"
cp "$HERE/build_fork.py" "$HERE/mixed_plan.py" "$HERE/delivery.py" "$HERE/delivery_node.py" "$HERE/verify_installed.py" "$HERE/README.md" "$TMP/Irving_H3_Director/irving_build_sources/"
mv "$TMP/Irving_H3_Director" "$DEST"
echo "Installed $DEST. Restart ComfyUI and refresh browser."
