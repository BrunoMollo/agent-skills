#!/usr/bin/env bash
set -euo pipefail

STOW_DIR="$HOME/.agents"

TARGETS=(
  "$HOME/.claude/skills"
  "$HOME/.gemini/config/skills"
  "$HOME/.cursor/skills"
)

# Add any T3 Code Antigravity provider skill directories
for dir in "$HOME"/.t3/userdata/providers/antigravity/*/config/skills; do
  if [ -d "$dir" ]; then
    TARGETS+=("$dir")
  fi
done

for target in "${TARGETS[@]}"; do
  mkdir -p "$target"
  echo "Stowing skills -> $target"
  stow --restow --dir="$STOW_DIR" --target="$target" skills
done

echo "Done."
