# Attic

Code removed from the application but not yet thrown away, because this project is not
under version control and a delete here has no undo.

## streamlit-retired-2026-11-18

The original Streamlit interface: `dashboard/` and the `app.py` that launched it. 2,951
lines. Retired on 18 Nov 2026 because the terminal had replaced it and it had stopped
telling the truth about the game:

- It iterated `situations.library.CASES` — the six authored names. The forty-eight
  procedural ones are registered at boot by `web/server.py`, so the Streamlit app never
  saw three quarters of the universe.
- It knew nothing about the five calls, `career/judgement.py`, `career/calibration.py`,
  the week, quarters, segments, covenants, the filings, the Excel drills, or
  `situations/macro.py`. Roughly three months of work was invisible to it.
- No test imported it, and nothing outside it imported it except its own launcher.
- Both interfaces wrote `data/career.json` with no locking, so running them together
  could lose a campaign. That was the reason to act rather than leave it sitting there.

To delete it for good:

    rm -rf _attic/

To bring it back, move `dashboard/` and `app.py` to the project root and reinstate
`streamlit>=1.40` and `plotly>=5.20` in `requirements.txt`. It will run, and it will be
wrong about the state of the game.
