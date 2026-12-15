# KickPlan – Deliverable 2

KickPlan helps volunteer youth football coaches plan a training session.
The coach enters tonight's details and gets a plan built from approved drills,
checked by a safety check. For D2 the AI is a mock and the real AI is added in D3.

## Install
```
python -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
```

## Run
```
python -m uvicorn web:app --reload
```
Then open http://127.0.0.1:8000 in a browser.

## Test
```
python -m pytest
```

## How the code matches my design
| Component (from my diagram) | File |
| --- | --- |
| Web client and API | web.py |
| Identity (mocked) | identity.py |
| Session Planning | session_planning.py |
| Drill Library | drill_library.py, drills.json |
| Drill Retriever | drill_retriever.py |
| Plan Generator (AI, mocked) | plan_generator.py |
| Safety Check | safety_check.py |
| Fallback Provider | fallback.py |
| Plan Store | plan_store.py |

To use a different AI, change the line `ai = MockPlanGenerator()` in web.py.

Code repository: https://github.com/YOUR-USERNAME/kickplan