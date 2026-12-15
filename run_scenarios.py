"""Runs 20 different sessions through the REAL AI and records what happened.
The results go in scenario_results.csv for the D3 test report.
Run it with: python run_scenarios.py   (takes a few minutes, needs internet)"""

import csv
import time

from drill_library import DrillLibrary
from drill_retriever import DrillRetriever
from plan_generator import GeminiPlanGenerator, AIError
from safety_check import SafetyCheck

ALL_KIT = ["cones", "bibs", "balls", "goals"]

# age, players, minutes, focus, equipment
SCENARIOS = [
    (7, 8, 45, "dribbling", ALL_KIT),
    (7, 6, 30, "shooting", ALL_KIT),
    (7, 10, 60, "passing", ["cones", "balls"]),
    (8, 10, 45, "dribbling", ALL_KIT),
    (8, 12, 60, "shooting", ALL_KIT),
    (8, 9, 45, "passing", ["balls"]),
    (9, 14, 60, "passing", ALL_KIT),
    (9, 10, 45, "dribbling", ["cones", "balls"]),
    (9, 16, 75, "shooting", ALL_KIT),
    (10, 14, 60, "passing", ALL_KIT),
    (10, 18, 90, "dribbling", ALL_KIT),
    (10, 12, 45, "shooting", ["balls", "goals"]),
    (11, 14, 60, "shooting", ALL_KIT),
    (11, 20, 75, "passing", ALL_KIT),
    (11, 8, 30, "dribbling", ["cones", "balls"]),
    (12, 18, 60, "shooting", ALL_KIT),
    (12, 22, 90, "passing", ALL_KIT),
    (12, 16, 60, "dribbling", ["cones", "bibs", "balls"]),
    (12, 6, 45, "passing", ["balls"]),
    (10, 30, 120, "passing", ALL_KIT),
]

retriever = DrillRetriever(DrillLibrary())
ai = GeminiPlanGenerator()
safety = SafetyCheck()
rows = []

for number, (age, players, minutes, focus, kit) in enumerate(SCENARIOS, start=1):
    details = {"age": age, "players": players, "minutes": minutes,
               "focus": focus, "equipment": kit}
    drills = retriever.find(details)
    start = time.time()
    try:
        plan = ai.make_plan(details, drills)
        problems = safety.check(plan, details, drills)
        if problems:
            result = "Failed safety check"
            notes = " ".join(problems)
        else:
            result = "Passed (" + plan["model"] + ")"
            notes = ", ".join(f"{a['name']} {a['minutes']}m" for a in plan["activities"])
    except AIError as error:
        result = "AI error"
        notes = str(error)[:150]
    seconds = round(time.time() - start, 1)

    print(f"{number:2}. U{age}, {players} players, {minutes} min, {focus}: {result} ({seconds}s)")
    rows.append([number, f"U{age}", players, minutes, focus, " ".join(kit), result, seconds, notes])
    time.sleep(13)

with open("scenario_results.csv", "w", newline="", encoding="utf-8") as file:
    writer = csv.writer(file)
    writer.writerow(["No.", "Age", "Players", "Minutes", "Focus", "Equipment",
                     "Result", "Seconds", "Notes"])
    writer.writerows(rows)

passed = sum(1 for row in rows if row[6].startswith("Passed"))
print(f"\n{passed} out of {len(rows)} passed. Results saved to scenario_results.csv")