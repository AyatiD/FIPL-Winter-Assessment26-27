import json

preds = {}
for line in open("predictions.jsonl", encoding="utf-8"):
    if line.strip():
        p = json.loads(line)
        preds[p["ticket_id"]] = p

data = json.load(open("data/tickets/practice_tickets.json", encoding="utf-8"))
for item in data:
    tid = item["input"]["ticket_id"]
    g, p = item["gold"], preds[tid]
    cited = [c["id"] for c in p["citations"]]
    if p["solvable_by_ai"]["value"] != g.get("solvable_by_ai"):
        print(tid, "SOLVABLE wrong: pred", p["solvable_by_ai"]["value"], "gold", g.get("solvable_by_ai"))
    if p["clarity"]["is_clear"] != g.get("is_clear"):
        print(tid, "CLARITY wrong: pred", p["clarity"]["is_clear"], "gold", g.get("is_clear"))
    if p["requires_technical_team"] != g.get("requires_technical_team"):
        print(tid, "ROUTING wrong: pred", p["requires_technical_team"], "gold", g.get("requires_technical_team"))
    if p["classification"]["module"] != g.get("module"):
        print(tid, "MODULE wrong: pred", p["classification"]["module"], "gold", g.get("module"))
    gs = g.get("relevant_source_ids") or []
    if gs and not set(gs) & set(cited):
        print(tid, "CITATION miss: cited", cited, "gold", gs)
print("done")