#!/bin/sh
cd "$(dirname "$0")"
export LD_LIBRARY_PATH=$PWD/bin
exec nice -n 10 bin/llama-server -m models/Ternary-Bonsai-2.5-27B-PTQ1_0.gguf -t 3 -c 16384 -np 1 -ctk q8_0 -ctv q8_0 -fa on --jinja --port 8089 --host 127.0.0.1 --temp 0.7 --top-p 0.8 --top-k 20 --min-p 0 --metrics --cache-ram 0 -ctxcp 4 "$@"
