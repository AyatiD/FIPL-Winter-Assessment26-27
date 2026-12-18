import json
from solution.retrieval import build_retriever
from solution.data_loader import ticket_text

r = build_retriever()
items = json.load(open("data/tickets/practice_tickets.json", encoding="utf-8"))

hits = {1: 0, 3: 0, 5: 0}
total = 0
for it in items:
    gold = set(it["gold"].get("relevant_source_ids") or [])
    if not gold:
        continue
    total += 1
    res = r.search(ticket_text(it["input"]), k=5)
    ids = [x["id"] for x in res]
    for k in hits:
        if gold & set(ids[:k]):
            hits[k] += 1
    if not gold & set(ids[:3]):
        print("MISS", it["input"]["ticket_id"], "gold:", sorted(gold), "got:", ids[:3])

print(f"\nTickets with gold sources: {total}")
for k, v in hits.items():
    print(f"hit@{k}: {v}/{total} = {v/total:.2f}")