#!/bin/sh
# usage: start_server.sh <gguf>   (weights quant under test; KV cache stays f16 so only the weights change)
cd "$(dirname "$0")"
export LD_LIBRARY_PATH=$PWD/bin
exec nice -n 10 bin/llama-server -m "$1" -t 2 -c 16384 -np 1 -fa on --jinja --port 8090 --host 127.0.0.1 --temp 0.7 --top-p 0.8 --top-k 20 --min-p 0 --metrics --cache-ram 0
