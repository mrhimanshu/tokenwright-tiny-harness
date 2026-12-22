#!/bin/sh
# copies the CPython 3.11 standard-library modules used as test files into src/
cd "$(dirname "$0")"; mkdir -p src
for m in shlex textwrap heapq fractions calendar statistics argparse _pydecimal; do cp /usr/lib/python3.11/$m.py src/; done
