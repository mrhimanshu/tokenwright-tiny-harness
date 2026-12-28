#!/bin/sh
# start server, wait until ready, run the (resumable) sweep, stop server
cd "$(dirname "$0")"
./start_server.sh $2 $3 >> server_$1.log 2>&1 &
SP=$!
until curl -s localhost:$3/health | grep -q ok; do sleep 2; done
./sweep_local.sh $1 >> sweep_$1.log 2>&1
kill $SP
echo BLOCKDONE
