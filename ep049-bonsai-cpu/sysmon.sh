#!/bin/sh
# every 30 s: UTC time, load1, container memory current, anon, file, throttled periods, llama-server RSS
while true; do
  P=$(pgrep -f "^bin/llama-server" | head -1)
  echo "$(date -u +%FT%TZ) $(cut -d' ' -f1 /proc/loadavg) $(cat /sys/fs/cgroup/memory.current) $(awk '/^anon /{a=$2} /^file /{f=$2} END{print a, f}' /sys/fs/cgroup/memory.stat) $(awk '/nr_throttled/{print $2}' /sys/fs/cgroup/cpu.stat) $(awk '/VmRSS/{print $2}' /proc/$P/status 2>/dev/null)"
  sleep 30
done
