# Project Progress

## Overview
Training LLMs to improve reasoning capabilities using Answer Set Programming (ASP) guided reward functions and grid puzzle datasets.

---

## Phase 1: Dataset Creation (1000 - 5000 samples)
- Collect grid puzzles of all dimensions
- ~~Use data enricher to create similar problems~~ *(marked as bad idea, especially for SLMs)*

---

## Phase 2: Supervised Fine-Tuning (SFT)
- Prepare SFT-LoRA curated data and code
- Write Terraform scripts to run SFT-LoRA training on AWS

---

## Phase 3: Reinforcement Learning from Feedback (RLF)

### Key Concepts
- **Why RLF over SFT?** 
  - With RLF, we don't need explicit LLM responses; we can easily generate final solutions
  - Easier to create reward functions and train the LLM
  - Current SFT approach trains LLM to write ASP code but doesn't improve core reasoning
  
- **Proposed Approach**
  - Generate reasoning traces from the LLM
  - Train using RLF to focus on reasoning improvements
  - Need generic datasets to benchmark reasoning progress before/after each stage

- **ASP-Guided Reward Function**
  - Using ASP to generate reference solutions for reward signal generation
  - Implements Baral's vision of ASP-guided reward functions
  - Reward function successfully created

---

## Key Novelties

1. **Demonstrate LLM Reasoning Improvement**: Show that LLMs can improve reasoning by solving grid puzzles
   - **[searched-by-ai]** Recommended benchmarks: 
     - **MATH-500** - 500 competition mathematics problems for multi-step reasoning evaluation
     - **GSM8K** - 1,319 grade-school math word problems (~90%+ frontier model performance)
     - **CommonsenseQA** - 12k+ multiple-choice questions requiring commonsense reasoning
     - **DROP** (Discrete Reasoning Over Paragraphs) - Reading comprehension with numerical reasoning
     - **WinoGrande** - 44k commonsense reasoning problems via pronoun resolution
     - **OpenBookQA** - Elementary science questions requiring commonsense + factual knowledge

2. **Optimize SFT-LoRA Training**: Find shortcuts for efficient training
   - Grid puzzles + instructions create huge context windows
   - Consider token-level selective training and gradient optimization
   - **[searched-by-ai]** Relevant papers on gradient optimization:
     - **EG-SPO** (Entropy-Gated Selective Policy Optimization) - Routes tokens based on predictive entropy; high-entropy tokens get full updates, low-entropy get attenuated updates (+3.8% AIME, +2.9% MATH)
     - **STAPO** (Spurious-Token-Aware Policy Optimization) - Silences rare spurious tokens (~0.01%) that disproportionately affect gradients while contributing minimally to reasoning
     - **SkipPipe** - Partial pipeline framework reducing training time by up to 55% while preserving convergence

3. **Fallback Publication Option**: If RLF cannot be implemented, SFT alone is publishable
   - Publishing grid puzzle solving capabilities to relevant journals/conferences

---

## Step-by-Step Implementation Plan

1. **Prepare Dataset** - Keep curated dataset ready (with 80-20 train-validation split)
2. **Implement SFT-LoRA** - Write code and explore qLoRA (quantized LoRA)
3. **Deploy Infrastructure** - Write Terraform code for AWS VM deployment
4. **Validate Improvements** - Create curated validation set and measure performance
5. **Expand Data** - If no improvements, gather more grid puzzles and ASP code examples
   - **[searched-by-ai]** ASP training datasets on HuggingFace:
     - **dt-lindberg/asp-arc-agi-data** - Large curated SFT corpus with cleaned ASP programs, reasoning traces, and LoRA adapters (~98k curated examples)
     - **timo-pierre-schrader/asp-solver-in-the-loop-preference-dataset** - Solver-in-the-loop generated training data with preference labels (chosen vs. rejected ASP encodings) using external Clingo solver feedback
6. **Scale Training** - Create additional training data as needed
7. **Achieve Target Accuracy** - Reach 90% accuracy on SFT tasks
8. **Implement RLF** - Deploy RLF training (requires significant compute resources)
9. **Benchmark Progress** - Evaluate reasoning improvements on benchmark datasets before/after each stage
10. **Write & Publish** - Prepare draft and manuscript for publication

---

## Aggressive Timeline

| Task | Duration |
|------|----------|
| Step 1-3 (Data + SFT setup + Infrastructure) | 3 hours |
| Steps 4-7 (Validation, scaling, achieving target accuracy) | ~15 days |
| Step 8 (RLF implementation) | ~15 days |
| Step 9 (Benchmarking) | Included in steps above |
| Step 10 (Writing & publishing) | ~30 days (after related work review) |

---

## Grid-puzzle data modules

These modules cover puzzle collection, synthetic data enrichment, and solution
generation. They are separate projects with separate input files; the
repository does not currently wire them together into an automatic pipeline.

### 1. `web-crawler-gridPuzzles`

The crawler uses Playwright to visit Puzzle Baron, select a grid size and
difficulty, and collect puzzle pages. The HTML parser extracts the story,
clues, answer table, category options, and page metadata. It builds a
normalized `Puzzle` text field alongside the individual `Grid`, `Difficulty`,
`Story`, `Clues`, `Table`, and `Options` columns.

Each crawl writes the collected pages to the configured JSON output
(`puzzles.json` by default). The module's `main.py` also takes the first
collected puzzle, parses it, and appends it to the configured CSV
(`grid-puzzles.csv` by default). The batch script `run.py` repeats this for
each supported grid size and difficulty until the CSV has 60 rows for each
combination.

Ordering is a separate operation in `order-puzzle.ipynb`, not part of the
crawler run. The notebook maps difficulties to `Easy < Moderate <
Challenging`, stable-sorts by difficulty and then stable-sorts by grid size.
The resulting order is therefore grid size first and difficulty within each
grid size, preserving input order among equal pairs. It also checks for
duplicates: when it finds any, it writes the de-duplicated data back to
`grid-puzzles.csv`; otherwise it writes `grid-puzzles-ordered.csv`.

### 2. `data-enricher`

The enricher reads its own `data/grid-puzzles.csv`; it does not read the
crawler's CSV path directly. To enrich crawler data, copy or otherwise provide
the crawler CSV at that input path first. For each eligible row (a non-empty
story), a LangGraph workflow asks the configured chat model to generate a
similar puzzle. In `easy` mode, it saves the generated puzzle without
verification. In `hard` mode, a verifier checks similarity and quality, and a
correction call runs once if the verifier rejects it. Corrected output is not
re-verified.

Generated rows are appended to the enricher's input CSV after each example.
The model endpoint and name are configurable with `BASE_URL`, `MODEL_NAME`,
and `OPENAI_API_KEY` (or a local `.env` file). The current entry point does
not import the puzzle loader that registers `grid-puzzle`, so the registry is
empty when `main.py` is run as-is; that import must be fixed for the documented
workflow to execute.

### 3. `grid-puzzle-solution-generator`

This module can use an LLM; its default `config/config.yaml` selects Gemini
2.5 Flash. The LLM provider abstraction also supports OpenAI-compatible
endpoints. `main.py` reads a configured input CSV and enables one processing
mode at a time:

- **Direct solution:** asks the LLM to solve each puzzle and write the filled
  grid to the output CSV.
- **Python or ASP verifier generation:** asks the LLM to generate verifier
  code for each puzzle. The Python path also asks the model to clean the code
  into executable Python. The verifier is tested against a candidate solution
  and may be regenerated up to three attempts when it raises an execution
  error (a verifier that runs but rejects clues does not trigger a retry).
- **Run a generated verifier:** loads verifier code from an intermediate CSV.
  The Python path enumerates candidate grids and checks clues with the
  verifier; the ASP path runs the generated encoding with Clingo.

Results are saved incrementally to the configured output CSV, and rows whose
`Key` is already present are skipped. The default configuration refers to
`data/grid-puzzles-sample.csv`, which is not present at that path in the
repository (a sample exists under `data/old/`); set `input_file` to an existing
CSV before running.