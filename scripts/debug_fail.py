import json, time, traceback
from solution.pipeline import _predict

items = json.load(open("data/tickets/practice_tickets.json", encoding="utf-8"))
for it in items:
    tid = it["input"]["ticket_id"]
    if tid in ("T-20003", "T-20014"):
        print(tid)
        try:
            p = _predict(it["input"], time.perf_counter())
            print(p["solvable_by_ai"]["reason"])
            print(p["telemetry"])
        except Exception:
            traceback.print_exc()
        print()