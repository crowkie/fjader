#!/bin/sh
set -eu
cd "$(dirname "$0")"
if command -v uv >/dev/null 2>&1; then
    exec python3 setup_portable.py --uv "$@"
fi
exec python3 setup_portable.py "$@"
