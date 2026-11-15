# Project Todo

## Completed
- [x] Initialize git repository
- [x] Initialize uv project (Python 3.12)
- [x] Create .gitignore file
- [x] Create project structure (src/subsum/, tests/)
- [x] Implement summarizer.py (core algorithm)
- [x] Implement cli.py (argparse, file I/O)
- [x] Write pytest tests for 4 test cases
- [x] Write README.md
- [x] Add `-m/--min-mask` option (CLI, `apply_minimum_mask()`, tests, README)
- [x] Remove duplicate networks in `apply_minimum_mask` and `summarize_networks`, with tests

## Done: rewrite on stdlib + fixes (2026-11-15)

Approved decisions:
- Summarization uses `ipaddress.collapse_addresses` instead of custom merge code
- All messages (errors and warnings) go to stdout, as the spec says
- Blank lines are ignored silently; any other unparseable line is skipped with a warning
- Entries with host bits set (e.g. `10.0.11.5/24`) are used as their network, with a warning
- /32 entries are written as bare IPs, both in the summarized output and with `-s`
- `-s` removes invalid lines from the file (the warning says "Removing")
- `-s` cannot be combined with `-o` or `-m`
- README states clearly that `-s` is destructive
- No ruff or Pylance (pyright) warnings

Tasks:
- [x] Replace custom merge code with `ipaddress.collapse_addresses`
- [x] Parse host-bit entries with a warning; ignore blank lines
- [x] Read UTF-8 (with or without BOM) and UTF-16 input; never crash on undecodable bytes
- [x] Write output in the input file's encoding and line-ending style
- [x] Report correct line numbers in warnings
- [x] Send all messages to stdout; print warnings before the "no valid entries" error
- [x] Count original entries in the console summary when `-m` is used
- [x] Reject `-s` with `-m`; warn when `-m 0` widens everything to 0.0.0.0/0
- [x] Fix the stale `-m 0` test; add CLI tests
- [x] Track uv.lock in git (no longer ignored); add ruff, pyright and pytest-cov as dev tools
- [x] Update README
- [x] Run tests, ruff and pyright; all clean (61 tests, 100% coverage)
