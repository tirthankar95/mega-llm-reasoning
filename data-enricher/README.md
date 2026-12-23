# Data Enricher

This package generates synthetic variations of grid-logic puzzle examples and
appends them to the source dataset. Its agentic workflow is implemented as a
LangGraph state graph: separate nodes give the language model the roles of
problem producer, quality verifier, and (in hard mode) correction writer.
These are sequential calls to the same configured chat model, not independent
agents.

## Workflow

For each input puzzle, the graph carries a shared state with the original
`example`, generated `producer` text, verifier `feedback`, corrected text, and
an `is_verified` flag.

### Easy mode

`START -> create -> END`

The model creates a similar problem statement from the input. The verifier
node is defined but is not connected in this mode, so easy mode does not check
the generated problem before saving it.

### Hard mode

`START -> create -> verify -> (END | correct_it -> END)`

The verifier assesses whether the generated problem is similar but not the same
as the original and returns structured feedback. A passing result ends the
workflow; a failing result invokes the correction node once. The corrected
result is not sent through verification again, so this is a bounded
produce-review-correct pipeline rather than a retry loop.

The implementation treats any mode other than `easy` as the hard path. Use
`easy` or `hard` to make the intended behavior explicit.

## Data flow

The `grid-puzzle` data loader reads
[`data/grid-puzzles.csv`](data/grid-puzzles.csv), yielding the puzzle text and
its grid, difficulty, story, clues, table, and options as metadata. Rows with an
empty story are skipped. The generated puzzle is parsed for its story and
clues, combined with the original metadata, appended to the in-memory
DataFrame, and written back to the same CSV after each example.

Each run also opens `log.txt` in write mode and records the original and
selected generated text. In easy mode this is the produced text. In hard mode
it is the corrected text after a failed verification, or the produced text
after a passing verification.

## Configuration

[`config.yaml`](config.yaml) controls the data loader, number of passes, and
workflow mode:

```yaml
data_type: grid-puzzle
epochs: 1
mode: easy
```

The model client uses `MODEL_NAME`, `OPENAI_API_KEY`, and `BASE_URL` from the
environment (also loaded from a local `.env` file). Defaults are `gpt-4`, an
empty API key, and `http://localhost:8080/v1`, respectively. The endpoint must
provide an OpenAI-compatible chat completions API. Do not put real credentials
in tracked files.

Set `THINKING` in [`main.py`](main.py) to `/no_think` (the default) or `""`
to control the suffix on the producer prompt.

## Main components

- [`main.py`](main.py) defines the typed workflow state, prompts, graph, model
  client, and per-example orchestration.
- [`dataloader/dataloader_factory.py`](dataloader/dataloader_factory.py)
  provides the loader interface and registry.
- [`dataloader/puzzle.py`](dataloader/puzzle.py) registers and implements the
  `grid-puzzle` CSV loader.
- [`extract_sections.py`](extract_sections.py) contains utilities for
  extracting original/generated text from logs and preparing paired puzzle
  data.

The loader registers when `dataloader.puzzle` is imported. Currently,
[`main.py`](main.py) imports the registry but does not import the puzzle loader,
so invoking the entry point as-is leaves the registry empty and raises an
error when it looks up `grid-puzzle`.

## Dependencies

The package requires Python 3.12 or newer. Dependencies are declared in
[`pyproject.toml`](pyproject.toml) and locked in `uv.lock`.


