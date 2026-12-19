import json
import os
from pathlib import Path


def f1(tp, fp, fn):
    if tp + fp + fn == 0:
        return 1.0          # no predicted and no gold positives
    return 2 * tp / (2 * tp + fp + fn)


def compute_metrics(items, preds):
    n = len(items)
    solv = tpc = 0
    c = {"tp": 0, "fp": 0, "fn": 0}
    t = {"tp": 0, "fp": 0, "fn": 0}
    hit = with_gold = 0
    cost = 0.0
    for it, p in zip(items, preds):
        g = it["gold"]
        solv += p["solvable_by_ai"]["value"] == g["solvable_by_ai"]
        gp, pp = (not g["is_clear"]), (not p["clarity"]["is_clear"])
        c["tp"] += gp and pp; c["fp"] += (not gp) and pp; c["fn"] += gp and (not pp)
        gp, pp = bool(g["requires_technical_team"]), bool(p["requires_technical_team"])
        t["tp"] += gp and pp; t["fp"] += (not gp) and pp; t["fn"] += gp and (not pp)
        gold_src = set(g.get("relevant_source_ids") or [])
        if gold_src:
            with_gold += 1
            hit += bool(gold_src & {x["id"] for x in p["citations"]})
        cost += p["telemetry"]["cost_usd"]
    return {
        "solvability_accuracy": round(solv / n, 4),
        "clarity_f1": round(f1(**c), 4),
        "technical_routing_f1": round(f1(**t), 4),
        "citation_hit_rate": round(hit / with_gold, 4) if with_gold else 0.0,
        "avg_cost_usd_per_ticket": round(cost / n, 4),
    }


def run_evaluation(gold_path, out_path, predictions_out=None):
    from .pipeline import predict_ticket
    items = json.load(open(gold_path, encoding="utf-8"))
    preds = [predict_ticket(it["input"]) for it in items]
    failed = [p["ticket_id"] for p in preds
              if "no usable answer" in p["solvable_by_ai"]["reason"]
              or "Processing failed" in p["solvable_by_ai"]["reason"]]
    if failed:
        print(f"ABORTED: {len(failed)} ticket(s) failed (LLM error, e.g. rate limit): {failed}")
        print("metrics.json was NOT written. Fix the cause and run again.")
        return {"aborted": True, "failed": failed}
    result = {
        "schema_version": "1.0",
        "candidate_name": os.environ.get("CANDIDATE_NAME", "Your Name"),
        "dataset": Path(gold_path).name,
        "n_tickets": len(items),
        "metrics": compute_metrics(items, preds),
    }
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2)
    if predictions_out:
        with open(predictions_out, "w", encoding="utf-8") as f:
            for p in preds:
                f.write(json.dumps(p, ensure_ascii=False) + "\n")
    return result