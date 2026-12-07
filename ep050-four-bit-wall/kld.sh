#!/bin/sh
# EP050 token-drift test. Q8_0 = reference (writes logits), then each lower quant reads the same text and is compared token by token.
cd "$(dirname "$0")"; export LD_LIBRARY_PATH=$PWD/bin
LEVELS=${LEVELS:-"Q2_K Q4_K_M Q3_K_M"}
for T in ${TEXTS:-chat agent}; do
  if [ ! -s kld/base_$T.bin ]; then
    echo "== base $T $(date -u +%T)"
    nice -n 10 bin/llama-perplexity -m models/Qwen3-4B-Q8_0.gguf -f kld/$T.txt -c 512 -b 512 -t 2 --kl-divergence-base kld/base_$T.bin > kld/base_$T.log 2>&1
  fi
done
for L in $LEVELS; do for T in ${TEXTS:-chat agent}; do
  echo "== $L $T $(date -u +%T)"
  nice -n 10 bin/llama-perplexity -m models/Qwen3-4B-$L.gguf -f kld/$T.txt -c 512 -b 512 -t 2 --kl-divergence-base kld/base_$T.bin --kl-divergence --chunks ${CHUNKS:-2} > kld/${L}_$T.log 2>&1
  grep -A40 "KL divergence statistics" kld/${L}_$T.log | grep -E "Mean    KLD|Same top|Median  KLD|99.0%   KLD" 
done; done
echo KLDDONE $(date -u +%T)
