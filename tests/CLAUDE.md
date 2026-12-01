# tests/

Each area's `CLAUDE.md` lists the tests that hold it; run only those while working, then the
whole suite once before calling the work done:

```bash
.venv/bin/python -m pytest -q tests/test_floor.py     # one area, seconds
.venv/bin/python -m pytest -q                         # everything, before done
```

## Rules

- `conftest.py` sandboxes `SAVE_PATH` and `MODELS_DIR` at import and fingerprints `data/` and `models/`; the run fails if the player's files change. Never weaken it (§1.1c-octies-septies).
- Confirm a new test by reintroducing the bug and watching it fail. Do mutations in a throwaway copy of the repo, never the live tree: `play.command` auto-reloads on source changes.
- `test_reference.py` skips unless the handbook is extracted in `reference/gatto/`.
- `density_snapshot.py` regenerates `fixtures/density_before.json`; do not regenerate it to make a failure pass.
