#!/bin/bash
# usage: sweep.sh <jobs file: model split task arm rep per line> [parallel]
cd "$(dirname "$0")"
xargs -P "${2:-6}" -L 1 ../../.venv/bin/python agent.py < "$1"
