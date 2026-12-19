import json
from solution.access import view_for

SECRET = "clear VAL_LOCK and apply HF-9.2.4-117"
pred = {
    "ticket_id": "T-X", "visibility": "technical_restricted", "requires_technical_team": True,
    "classification": {"module": "inventory"},
    "clarity": {"is_clear": True, "missing_information": [], "suggested_rewrite": None},
    "solution": {"summary": "This issue needs the technical team.", "steps": [], "audience": "client"},
    "technical_solution": {"root_cause_hypothesis": "lock", "fix_steps": [SECRET]},
    "citations": [{"id": "T-10002"}], "confidence": 0.8,
}

def text(**kw):
    return json.dumps(view_for(pred, **kw))

cases = {
    "client": dict(role="client"),
    "support": dict(role="support"),
    "functional": dict(role="functional"),
    "dev, wrong user": dict(role="developer", user="dev_1", assigned_to="dev_2"),
    "dev, no assignment": dict(role="developer", user="dev_1"),
    "bad role": dict(role="admin", user="dev_1", assigned_to="dev_1"),
    "client claiming dev user": dict(role="client", user="dev_1", assigned_to="dev_1"),
}
for name, kw in cases.items():
    assert SECRET not in text(**kw) and "technical_solution" not in text(**kw), name
assert SECRET in text(role="developer", user="dev_1", assigned_to="dev_1")
print("access control: all checks passed")