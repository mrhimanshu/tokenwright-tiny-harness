#!/bin/bash
# usage: run_plugin.sh <workspace> <model> <outjson>
WS=$1; MODEL=$2; OUT=$3
PLUGIN=/tmp/tw43src/cpo/plugins/claude-security
export CLAUDE_CONFIG_DIR=/tmp/tw43cfg DISABLE_TELEMETRY=1 CLAUDE_SECURITY_SCAN_TIP=off
export ANTHROPIC_API_KEY="$(cat ~/.config/anthropic/key)"
cd "$WS" && /opt/claude-npm/bin/claude -p "/claude-security:claude-security triage bandit.sarif in this folder. I accept the time and token cost; this is my own test code. Do not ask me anything, use defaults for every choice, and run the triage to the end." \
  --plugin-dir "$PLUGIN" --model "$MODEL" --permission-mode bypassPermissions --output-format json > "$OUT" 2> "$OUT.err"
echo "exit $?"
