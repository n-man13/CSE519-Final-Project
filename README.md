# CSE519 20 Questions with LLMs

This project evaluates local language models playing the roles of questioner
and answerer in a game of 20 Questions. The research proposal is available in
[PROJECT_PROPOSAL.md](PROJECT_PROPOSAL.md).

## Requirements

- Python 3.10 or newer
- [Ollama](https://ollama.com/) for running a local model

## Setup

From the repository root, create a virtual environment and install the project:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -e ".[test]"
```

## Run the tests

```bash
.venv/bin/python -m pytest
```

## Run games

Start Ollama and download a model:

```bash
ollama pull llama3.2
```

Run a requested number of games. If `--games` is omitted, the command prompts
for the count in the terminal:

```bash
.venv/bin/python -m twenty_questions.cli \
  --model llama3.2 \
  --games 10
```

To use separate models for the two roles:

```bash
.venv/bin/python -m twenty_questions.cli \
  --questioner-model Thox-ai/thoxhuman-chat-8b \
  --answerer-model vanta-research/apollo-astralis-4b \
  --keep-alive 10m \
  --games 10
```

Each game randomly selects a word from the starter vocabulary. To use one
deterministic word for every game, add `--secret-word penguin`. All transcripts
and aggregate metrics are saved to `results/games.json` by default; use
`--output` to choose another path.

To run every ordered questioner/answerer pairing in a model set (including
self-play), use `--models`. In this mode, `--games` is the number of games per
pair. For example, this produces 16 pairs and 160 games; `--seed` makes the
same sequence of secret words recur for every pair:

```bash
.venv/bin/python -m twenty_questions.cli \
  --models llama3.2 vanta-research/apollo-astralis-4b \
    Thox-ai/thoxhuman-chat-8b huihui_ai/qwen3.5-abliterated:4B \
  --games 10 \
  --seed 519 \
  --output results/pairwise-10.json
```

Increase `--games` to `100` to run 100 games for every pair using the same
command. Matrix output is written to `results/model-pairings.json` by default
and includes per-pair transcripts and aggregate metrics. Matrix files are
atomically checkpointed after each game; if a run is interrupted, repeat the
same command with `--resume` and the same `--output` path to continue it. A
checkpoint records its status and completed-game count so partial results are
distinguishable from a completed experiment. Individual Ollama requests time
out after 600 seconds by default; adjust `--request-timeout` for slower models.
Responses are capped at 128 generated tokens by default (`--max-response-tokens`)
to prevent unbounded reasoning output and keep the sweep practical. Pass
`--disable-thinking` to disable extended thinking on Ollama models that support
it; both settings are recorded in each matrix checkpoint and must match when
resuming.

The JSON includes these auditable metrics for each game and averages/counts
across the batch:

- guess performance: win indicator and questions used
- question quality: information gain for recognized vocabulary categories
- answer variation: normalized entropy of yes/no answers
- answerer truthfulness: correctness against curated vocabulary facts
- question humanness: deterministic clarity, format, length, and repetition heuristics
- computational efficiency: per-turn/total latency and host process RAM delta
- per-role Ollama memory: loaded, RAM, and VRAM peak/average snapshots for the
  questioner and answerer

Per-turn entries contain `questioner_memory` and `answerer_memory` objects.
Each object reports Ollama `loaded_bytes`, estimated CPU `ram_bytes`
(`size - size_vram`), and reported `vram_bytes`. `null` means Ollama memory
inventory was unavailable; zeroes mean the model was not observed as loaded.

Unavailable hardware measurements, such as VRAM when the host does not expose
it, are recorded as `null` rather than estimated.

The game strips common `<think>...</think>` reasoning blocks before parsing
model answers. If an answer is still not clearly `yes` or `no`, it automatically
re-prompts the answerer with a strict one-word format before failing explicitly.

## Plot experiment results

Install the optional plotting dependency:

```bash
python -m pip install -e ".[plots]"
```

Generate a win-rate heatmap, response-latency chart, loaded-memory versus
win-rate chart, and (when at least two models have known parameter counts and
loaded-memory readings) a parameter-count versus loaded-memory chart for each
result file. When multiple files are supplied, a questioner win-rate
comparison chart is also created:

```bash
python scripts/plot_results.py \
  results/wsl-pairwise-4models-10-seed519-nothink512.json \
  results/100games.json \
  --output-dir plots
```

The script accepts pairwise matrix/checkpoint JSON, batch JSON, and individual
game JSON. It plots games already present in an incomplete checkpoint and
labels the plots with that checkpoint's status and completed-game count.
Answer-generation latency reflects retries when present in the input data.
The memory plot uses a model-level scatter chart: questioner win rate is shown
separately from answerer hold rate (the fraction of games where the questioner
did not guess correctly). It uses the median per-game peak loaded bytes for
each role and labels each point with its win count and available game count.
The parameter-count chart uses model parameter counts reported by Ollama for
the four models in the pairwise experiment and the median per-game peak loaded
bytes across both roles. It is a scatter plot to avoid implying a continuous
trend from a small number of models.

## Project layout

```text
src/twenty_questions/  Game engine, model adapter, vocabulary, and CLI
scripts/                Result visualization utilities
tests/                  Unit tests
results/                Generated game transcripts
PROJECT_PROPOSAL.md     Research proposal and references
```
