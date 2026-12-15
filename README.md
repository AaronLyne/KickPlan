# KickPlan

An AI session planner for volunteer grassroots youth football coaches (U7 to U12).
A coach enters age group, players, minutes, equipment and focus. KickPlan picks
approved, age-appropriate drills, asks Google Gemini to build a session from ONLY
those drills, safety-checks it (FAI game sizes, age, session length) and shows it.
If the AI is unavailable or its plan fails the check, the coach gets a ready-made
plan and is told why.

IS3329 individual project, Aaron Lyne, UCC.

## Install

Needs Python 3.13 (3.11+ should work).

    python -m venv .venv
    .venv\Scripts\activate
    python -m pip install -r requirements.txt

## Add a Gemini API key

1. Get a free key at https://aistudio.google.com (API Keys, Create API key).
2. In a terminal, run (with your own key):

       setx GEMINI_API_KEY "your-key-here"

3. Close and reopen the terminal (or PyCharm).

The key is only read from this environment variable. Never put it in the code.
Without a key the app still runs: every plan will be the ready-made plan.

## Run

    python -m uvicorn web:app --reload

Then open http://127.0.0.1:8000

## Test

    python -m pytest

36 tests. They use a fake AI, so they don't need a key or the internet.

To test against the real AI with 20 different sessions (uses about 20-40 AI requests):

    python run_scenarios.py

Results are saved to scenario_results.csv.

## Files

| File | Component |
| --- | --- |
| web.py | Web pages (FastAPI) and the personal-info check |
| session_planning.py | Runs the steps: retrieve, AI, safety check, fallback, save |
| drill_library.py, drills.json | The 10 approved drills |
| drill_retriever.py | Picks drills by age, equipment and focus |
| plan_generator.py | AI interface: pretend AI (Mock) and real AI (Gemini, with a backup model) |
| safety_check.py | Checks every plan before the coach sees it |
| fallback.py | The ready-made plan |
| plan_store.py | Saves plans (in memory for the prototype) |
| identity.py | Demo login |
| test_kickplan.py | Automated tests |
| run_scenarios.py | 20-scenario test against the real AI |

## AI models

Main: gemini-4-hydrogen. Backup: gemini-3.5-flash-lite (used if the main model is
busy, slow or out of quota). Change them in plan_generator.py.