import json
from solution.pipeline import predict_ticket

items = json.load(open("data/tickets/practice_tickets.json", encoding="utf-8"))
for it in items:
    p = predict_ticket(it["input"])
    g = it["gold"]
    print(it["input"]["ticket_id"], it["input"]["subject"])
    print("  solvable:", p["solvable_by_ai"]["value"], "| gold:", g["solvable_by_ai"])
    print("  clear:   ", p["clarity"]["is_clear"], "| gold:", g["is_clear"])
    print("  module:  ", p["classification"]["module"], "| gold:", g["module"])
    print("  tech:    ", p["requires_technical_team"], "| gold:", g["requires_technical_team"])
    print("  cited:   ", [c["id"] for c in p["citations"]], "| gold:", g.get("relevant_source_ids"))
    print("  conf:", p["confidence"], "| ms:", p["telemetry"]["latency_ms"], "| cost:", p["telemetry"]["cost_usd"])
    print("  PUBLIC:", (p["solution"] or {}).get("summary"))
    print()