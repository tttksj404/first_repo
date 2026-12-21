#!/bin/zsh

script_dir="$(cd "$(dirname "$0")" && pwd)"
exec /usr/bin/env python3 "$script_dir/jpg_under_100kb.py" "$@"
