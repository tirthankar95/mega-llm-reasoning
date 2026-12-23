# Grid-puzzle solution generator

This project takes existing logic-grid puzzles written as natural-language
stories, clues, tables, and category options, and generates solutions or
executable puzzle-specific code. It compares three strategies: ask an LLM
directly, generate a Python clue verifier and search candidate grids, or
generate an Answer Set Programming (ASP) encoding and solve it with Clingo.
It generates *solutions and verifier code*, not new puzzle descriptions.

## Setup

From the repository root, create an environment for this project:

```bash
cd grid-puzzle-solution-generator
uv venv .venv
source .venv/bin/activate
uv pip install -r requirements.txt
```

Python 3.10 or later is required by the source syntax. There is currently no
dependency manifest in this directory; the packages above are the direct
runtime dependencies. The Python `clingo` package supplies the solver used by
the application.

The default configuration is [`config/config.yaml`](config/config.yaml). Its
`input_file` points to `data/grid-puzzles-sample.csv`, which is not present
there. The examples below use the available
[`data/old/grid-puzzles-sample.csv`](data/old/grid-puzzles-sample.csv) instead.

### Configure the LLM

Edit the `llm` section of `config/config.yaml` **before** running an
LLM-based mode:

- **Gemini / Vertex AI:** set `provider: gemini` and a Gemini `model_name`.
  The current adapter uses Vertex AI with the hard-coded Google Cloud project
  `gd-gcp-gridu-genai` and temperature `0.2`. Set up appropriate Google
  application default credentials and project access, or change the project
  in [`llms/gemini.py`](llms/gemini.py). Although the adapter reads an API-key
  setting, it does not pass that key to the client.
- **Local OpenAI-compatible server:** set `provider: openai` and
  `model_name: local`. The adapter connects to `http://localhost:8080/v1`
  and uses `X` as the default API key. Start a compatible server separately.
- **OpenAI:** set `provider: openai`, set `model_name` to the desired model,
  and configure `api_key`. For example, export `OPENAI_API_KEY` and use
  `api_key: ${oc.env:OPENAI_API_KEY}` in the YAML. Do not commit credentials.

The LLM factory reads `config/config.yaml` directly at import time, separately
from Hydra. Consequently, Hydra command-line overrides of `llm.*` and
`--config-name` do **not** reliably change the provider used by the graphs.
The alternative YAML files in `config/` are starting points, not automatically
selected provider profiles; copy the desired `llm` settings into the active
`config.yaml`.

Optional LangSmith tracing uses the standard LangSmith environment variables,
such as `LANGSMITH_TRACING`, `LANGSMITH_API_KEY`, and `LANGSMITH_PROJECT`.
The entry point loads a local `.env` file.

Set `THINKING` in [`prompt/__init__.py`](prompt/__init__.py) to `/no_think`
(the default) or `""` to control the suffix on LLM prompts.

## Input and output

The input CSV must have a unique `Key` and a `Puzzle` column. Each `Puzzle`
contains the story, numbered clues, pipe-delimited grid, and category options;
see the sample CSV. The Python search and ASP execution paths also parse this
specific text layout.

Each run selects at most one mode in the configuration. Hydra overrides use
`key=value` syntax. Results are saved incrementally when `save_results=true`:

| Mode | Output columns | Purpose |
| --- | --- | --- |
| `llm_direct` | `Key`, `Solution` | Ask the LLM to fill the logic-puzzle. |
| `llm_verifier_py` | `Key`, `Code` | Generate a Python `verify(grid)` function. |
| `llm_verifier_asp` | `Key`, `Code` | Generate a Clingo ASP program. |
| `run_llm_verifier` | `Key`, `Code`, `Solution` | Execute previously saved code, joined to puzzles by `Key`. |

An existing output file is used for resuming: keys already present are
skipped, including when `save_results=false`. Use a new output file for a
fresh run or when switching modes; existing output schemas are not migrated.
When saving is disabled, results are not written to a CSV and are not
necessarily printed. Verifier generation saves the original model response
as `Code`, even if execution checks failed; inspect generated code and
terminal output before using it.

## Run the strategies

The examples assume the checked-in default configuration, in which
`run_llm_verifier.enable` is `true`. If you change the configuration, ensure
all other modes are disabled. Pick a fresh output path for each run.

### 1. Direct LLM solution

```bash
python main.py \
  input_file=data/old/grid-puzzles-sample.csv \
  output_file=outputs/direct.csv \
  run_llm_verifier.enable=false \
  llm_direct.enable=true
```

The model is prompted to reason through the clues and return a filled grid.
There is no independent programmatic verification of its answer.

### 2. Generate a Python verifier

```bash
python main.py \
  input_file=data/old/grid-puzzles-sample.csv \
  output_file=outputs/verifier-py.csv \
  run_llm_verifier.enable=false \
  llm_verifier_py.enable=true
```

The requested verifier defines `verify(grid)` and returns
`(reward, failed_clues)`, where the grid is a list of rows, the reward is the
fraction of clues satisfied, and `failed_clues` contains zero-based indices.
The generation graph tests it on one candidate grid and retries execution
errors up to three attempts.

### 3. Generate an ASP encoding

```bash
python main.py \
  input_file=data/old/grid-puzzles-sample.csv \
  output_file=outputs/verifier-asp.csv \
  run_llm_verifier.enable=false \
  llm_verifier_asp.enable=true
```

The model is asked to encode the categories, one-to-one assignments, and
clues as a standalone Clingo program. The graph extracts code, tries it with
Clingo, and retries execution errors up to three attempts. Generation and
retry prompts include the guidance in [`prompt/skills.md`](prompt/skills.md).

### 4. Execute Python or ASP code

Provide a CSV with `Key` and `Code` columns, either generated above or
authored separately. Only keys present in **both** CSVs are processed; keep
the intermediate and output paths different.

```bash
# Search candidate grids with Python verifier code.
python main.py \
  input_file=data/old/grid-puzzles-sample.csv \
  output_file=outputs/solutions-py.csv \
  run_llm_verifier.enable=true \
  run_llm_verifier.type=py \
  run_llm_verifier.intermediate_file=outputs/verifier-py.csv

# Solve ASP encodings with Clingo.
python main.py \
  input_file=data/old/grid-puzzles-sample.csv \
  output_file=outputs/solutions-asp.csv \
  run_llm_verifier.enable=true \
  run_llm_verifier.type=asp \
  run_llm_verifier.intermediate_file=outputs/verifier-asp.csv
```

These runs do not call the LLM, but the main entry point still imports the
provider packages and initializes the configured provider objects.

For Python, the solver enumerates permutations of each unfilled category and
returns the first grid with no failed clues. With `n` rows and `m - 1`
unfilled categories of `n` options, this can require up to
`(n!)^(m-1)` candidates. The outer search and individual verifier calls
each have a 120-second timeout. For ASP, Clingo runs the program and the
runner extracts pairs from the shown answer-set atoms; the output is a list
of pairs, not a formatted grid.

**Trust and correctness:** generated Python is executed as code in a child
process, not a security sandbox. Run only trusted, reviewed code in an
appropriately isolated environment. Execution success does not prove that the
generated code correctly represents the clues. In particular, a Python
verifier that runs but rejects the test candidate does not trigger a retry,
and an ASP program with no answer set does not necessarily raise an error.
The graphs save the original response rather than the separately cleaned code;
for ASP, the code that is later executed may therefore differ from the code
tested during generation.

## Configuration reference

| Setting | Meaning |
| --- | --- |
| `input_file` | Input puzzle CSV. |
| `output_file` | Destination CSV; created along with its parent directories if needed. |
| `save_results` | Whether to write results (`true` or `false`). |
| `llm.provider` | `gemini` or `openai`; edit the active YAML as described above. |
| `llm.model_name` | Provider model name; `local` selects the local OpenAI-compatible endpoint. |
| `llm.api_key` | Optional configured API key; used by the OpenAI adapter, not passed to the Gemini client. |
| `llm_direct.enable` | Enable direct solution generation. |
| `llm_verifier_py.enable` | Enable Python verifier generation. |
| `llm_verifier_asp.enable` | Enable ASP encoding generation. |
| `run_llm_verifier.enable` | Enable execution of an existing verifier CSV. |
| `run_llm_verifier.type` | Execution backend: `py` or `asp`. |
| `run_llm_verifier.intermediate_file` | CSV containing `Key` and `Code` to execute. |

Only one mode may be enabled; enabling none performs no processing. The
checked-in default enables Python verifier execution, so it requires both an
existing puzzle input and the configured intermediate CSV. The older
[`llm_verifier.sh`](llm_verifier.sh) uses obsolete configuration keys and
does not describe the current entry point; use the commands above instead.

## Agentic workflow

The graphs are implemented with LangGraph. They use shared state and LLM
prompt templates, with a bounded feedback loop for code generation:

```text
CSV row (Key, Puzzle)
       |
       +-- direct --> solution prompt --> LLM --> Solution
       |
       +-- Python / ASP --> verifier prompt --> LLM-generated code
                                ^                  |
                                |             extraction prompt
                                |                  |
                                |       execute/check candidate code
                                |                  |
                                +--- execution error, up to 3 attempts
                                                   |
                                          original Code --> CSV

Puzzle CSV + Code CSV -- inner join on Key --> Python search or Clingo
                                           --> Solution CSV
```

For Python generation, the first candidate comes from the permutation
generator. The extraction node produces cleaned code, but the Python execution
check uses the original response. For ASP, the execution check uses the
cleaned response. In both cases, the feedback loop reacts to execution
exceptions, not semantic correctness; after the last attempt it exits even
on error. The main entry point persists only the original code, not the
feedback, attempt count, or cleaned code.

## Project layout

```text
grid-puzzle-solution-generator/
├── main.py                 # Hydra entry point and mode dispatch
├── filemanager.py          # Incremental CSV output and resume-by-Key
├── llm_direct.py           # Direct-solution LangGraph
├── llm_verifier_py.py      # Python verifier generation and feedback graph
├── llm_verifier_asp.py     # ASP generation and feedback graph
├── llms/                   # Provider registry and Gemini/OpenAI adapters
├── prompt/                 # Direct, Python, ASP, and offline example prompts
├── utils/                  # Puzzle parsing, Python search/execution, Clingo
├── config/                 # Active and example Hydra configurations
├── data/                   # Puzzle CSVs, results, preparation notebooks, ASP UI
└── traces/                 # LangSmith trace download helper
```

See [`data/README.md`](data/README.md) for dataset preparation and notebooks.
The optional local ASP annotation UI can be started with
`python data/fill_asp/puzzle_ui.py --port 8000`; it edits its default CSV in
place. Use `--csv PATH` to select another CSV. The trace helper can be run as
`python traces/download.py` with LangSmith configured; it writes `output.txt`
in the current directory.
