import argparse
import json
import sys
import time

from dotenv import load_dotenv

load_dotenv()


def cmd_index(a):
    from .retrieval import build_retriever
    r = build_retriever(a.tickets)
    print(f"Indexed {len(r.docs)} documents from {a.tickets}")


def cmd_predict(a):
    from .pipeline import predict_ticket, manual_prediction
    n = 0
    with open(a.input, encoding="utf-8-sig") as fin, open(a.output, "w", encoding="utf-8") as fout:
        for lineno, line in enumerate(fin, 1):
            if not line.strip():
                continue
            try:
                ticket = json.loads(line)
                if not isinstance(ticket, dict):
                    raise ValueError("not an object")
                pred = predict_ticket(ticket)
            except Exception as e:
                pred = manual_prediction({"ticket_id": f"unknown-line-{lineno}"},
                                         time.perf_counter(), {}, f"Bad input line: {e}")
            fout.write(json.dumps(pred, ensure_ascii=False) + "\n")
            fout.flush()
            n += 1
    print(f"Wrote {n} predictions to {a.output}")


def cmd_evaluate(a):
    from .evaluate import run_evaluation
    res = run_evaluation(a.gold, a.out, a.predictions_out)
    print(json.dumps(res, indent=2))


def cmd_view(a):
    from .access import view_for
    with open(a.predictions, encoding="utf-8-sig") as f:
        for line in f:
            if line.strip():
                p = json.loads(line)
                if p.get("ticket_id") == a.ticket_id:
                    print(json.dumps(view_for(p, a.role, a.user, a.assigned_to), indent=2, ensure_ascii=False))
                    return
    print(json.dumps({"error": f"ticket {a.ticket_id} not found"}))
    sys.exit(1)


def main():
    ap = argparse.ArgumentParser(prog="solution")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("index"); p.add_argument("--tickets", required=True); p.set_defaults(f=cmd_index)
    p = sub.add_parser("predict"); p.add_argument("--input", required=True)
    p.add_argument("--output", required=True); p.set_defaults(f=cmd_predict)
    p = sub.add_parser("evaluate"); p.add_argument("--gold", required=True)
    p.add_argument("--out", required=True); p.add_argument("--predictions-out", default=None)
    p.set_defaults(f=cmd_evaluate)
    p = sub.add_parser("view"); p.add_argument("--predictions", required=True)
    p.add_argument("--ticket-id", required=True)
    p.add_argument("--role", required=True, choices=["client", "support", "functional", "developer"])
    p.add_argument("--user", default=None); p.add_argument("--assigned-to", default=None)
    p.set_defaults(f=cmd_view)

    a = ap.parse_args()
    a.f(a)


main()