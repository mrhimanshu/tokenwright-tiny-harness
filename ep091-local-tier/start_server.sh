#!/bin/sh
# usage: start_server.sh <gguf> <port>
B=/data/projects/Tokenwright/EP049-bonsai-cpu/lab/bin
cd "$(dirname "$0")"
export LD_LIBRARY_PATH=$B
exec nice -n 10 $B/llama-server -m "models/$1" -t 3 -c 8192 -np 1 -fa on --jinja --port $2 --host 127.0.0.1 --cache-ram 0 -ctk q8_0 -ctv q8_0
