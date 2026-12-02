#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$(readlink -f "$0")")"
output="results/pairwise-10-nothink.json"
resume_args=()

if [[ -f "$output" ]] && \
   [[ "$(.venv/bin/python -c 'import json,sys; print(json.load(open(sys.argv[1])).get("status", ""))' "$output")" == "running" ]]; then
  resume_args+=(--resume)
fi

exec .venv/bin/python -m twenty_questions.cli \
  --models llama3.2 vanta-research/apollo-astralis-4b Thox-ai/thoxhuman-chat-8b \
  --games 10 \
  --seed 519 \
  --output "$output" \
  --keep-alive 0 \
  --max-response-tokens 512 \
  --disable-thinking \
  --request-timeout 900 \
  "${resume_args[@]}"
