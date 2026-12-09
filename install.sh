#!/bin/sh
# Installs the three skills for Claude Code on this machine (personal skills folder).
set -e
cd "$(dirname "$0")"
./sync.sh
mkdir -p "$HOME/.claude/skills"
for s in skills/*/; do
  name=$(basename "$s")
  rm -rf "$HOME/.claude/skills/$name"
  cp -R "$s" "$HOME/.claude/skills/$name"
done
echo "installed into ~/.claude/skills: $(ls skills | tr '\n' ' ')"
