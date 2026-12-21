# Data notebooks

# Important 
`asp-tbd.csv` contains all the puzzles that can be potentially filled. 
`fill_asp` contains is the UI we are using to fill the puzzles. Currently using LLMs, we can't fill the data, as its inaccurate. 
`dataset.csv` contains the dataset we want to train using LoRA. This is a filtered version of `asp-tbd.csv`. 

---

The notebooks in this folder prepare puzzle datasets and experiment with
Answer Set Programming (ASP). CSV paths are relative to the notebook's working
directory.

- [`create_key.ipynb`](create_key.ipynb) — Reads `grid-puzzles-ordered.csv`,
  assigns each row a UUID `Key`, writes `grid-puzzles.csv`, and checks that
  every key is unique.
- [`create_small_sample.ipynb`](create_small_sample.ipynb) — Takes a
  reproducible sample of two puzzles for each `Grid` and `Difficulty`
  combination from `grid-puzzles.csv`, then writes `grid-puzzles-sample.csv`.
- [`create_asp_puzzles.ipynb`](create_asp_puzzles.ipynb) — Joins puzzle text
  from `grid-puzzles.csv` with `partial_solution.csv`, adds an MD5-based key
  for each puzzle, writes `asp-tbd.csv`, and reports the fraction of rows with
  verifier code.
- [`fill_asp/check.ipynb`](fill_asp/check.ipynb) — Loads `asp-tbd.csv` and
  counts rows whose `Code` field is populated.
- [`merge_puzzles.ipynb`](merge_puzzles.ipynb) — Matches the sample puzzle
  data with generated ASP results using a normalized puzzle-text hash, keeps
  the `Key`, `Puzzle`, `Code`, and `Solution` columns, and writes rows not
  marked `Incorrect verification code` to `dataset.csv`.
- [`fill_asp/clingo.ipynb`](fill_asp/clingo.ipynb) — Installs Clingo, defines
  a helper to run ASP programs and print all answer sets, then demonstrates
  hand-written ASP encodings for several grid puzzles. It is an ASP-solving
  experiment and does not read or write the dataset CSVs.

