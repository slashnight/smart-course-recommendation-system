import sys
from ai_engine import AIEngine
from app import courses

engine = AIEngine(courses)
start_completed = ['Data Structures']
remaining = [c["name"] for c in courses if c["name"] not in start_completed]
schedule, msg = engine.csp_scheduling(remaining, max_semesters=4)

if schedule:
    print("Success:")
    semesters = {}
    for c, sem in schedule.items():
        semesters.setdefault(sem, []).append(c)
    for sem in sorted(semesters.keys()):
        print(f"Sem {sem}: {semesters[sem]}")
else:
    print("Failed:", msg)
