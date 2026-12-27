#!/bin/zsh
# Double-click this file (or run it in Terminal) to play Backgammon.
cd "$(dirname "$0")"
exec python3 backgammon.py "$@"