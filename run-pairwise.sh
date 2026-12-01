#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$(readlink -f "$0")")"
exec .venv/bin/python -m twenty_questions.cli \
  --models llama3.2 vanta-research/apollo-astralis-4b Thox-ai/thoxhuman-chat-8b \
  --games 10 \
  --seed 519 \
  --output results/pairwise-10-redo.json \
  --keep-alive 0 \
  --request-timeout 900 \
  --resume
