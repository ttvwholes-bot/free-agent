#!/usr/bin/env bash
# Free Agent launcher for Linux: runs free_agent.py with Python 3.
cd "$(dirname "$0")" || exit 1
if ! command -v python3 >/dev/null 2>&1; then
  echo "Python 3 is not installed. On Ubuntu: sudo apt install python3"
  exit 1
fi
exec python3 free_agent.py "$@"
