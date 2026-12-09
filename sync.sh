#!/bin/sh
# Copies the shared engine, references and example into each skill, so every skill folder works on its own.
# Edit core/ and shared/, then run this. Never edit the copies under skills/*/scripts, references or examples.
set -e
cd "$(dirname "$0")"
for s in skills/*/; do
  rm -rf "$s/scripts" "$s/references" "$s/examples"
  mkdir -p "$s/scripts"
  cp core/trip.py "$s/scripts/trip.py"
  cp -R core/tripkit "$s/scripts/tripkit"
  cp -R shared/references "$s/references"
  cp -R shared/examples "$s/examples"
  find "$s" -name "__pycache__" -type d -prune -exec rm -rf {} +
done
echo "synced: $(ls skills | tr '\n' ' ')"
