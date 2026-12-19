import json

ROLES = {"client", "support", "functional", "developer"}
CLIENT_MSG = "This ticket has been escalated to the technical team."


def is_assigned_developer(role, user, assigned_to):
    return role == "developer" and bool(user) and bool(assigned_to) and user == assigned_to


def _safe_minimal(pred, role):
    return {"ticket_id": pred.get("ticket_id"), "viewer_role": role,
            "status": "escalated_to_technical_team", "message": CLIENT_MSG}


def view_for(pred, role, user=None, assigned_to=None):
    """Return only what this viewer may see. Plain code, no LLM involved."""
    role = (role or "").strip().lower()
    if role not in ROLES:
        role = "client"                      # unknown role -> least privilege
    full = is_assigned_developer(role, user, assigned_to)
    technical = bool(pred.get("requires_technical_team")) or pred.get("visibility") == "technical_restricted"
    clarity = pred.get("clarity") or {}
    sol = pred.get("solution")

    out = {
        "ticket_id": pred.get("ticket_id"),
        "viewer_role": role,
        "module": (pred.get("classification") or {}).get("module"),
        "is_clear": clarity.get("is_clear"),
        "missing_information": clarity.get("missing_information", []),
        "suggested_rewrite": clarity.get("suggested_rewrite"),
        "confidence": pred.get("confidence"),
    }
    if role != "client":
        out["citations"] = [c.get("id") for c in (pred.get("citations") or [])]

    if pred.get("visibility") == "manual":
        out["status"] = "routed_to_a_person"
        out["solution"] = None
    elif not technical:
        out["status"] = "direct"
        out["solution"] = sol
    elif full:
        out["status"] = "technical_fix_available"
        out["solution"] = sol
        out["technical_solution"] = pred.get("technical_solution")
    elif role == "client":
        out["status"] = "escalated_to_technical_team"
        out["message"] = CLIENT_MSG
    else:
        out["status"] = "technical_ticket"
        out["is_technical"] = True
        out["summary"] = (sol or {}).get("summary") or CLIENT_MSG

    # Last line of defence: if any piece of the technical fix appears in what we are
    # about to show a non-assigned viewer, show the minimal safe view instead.
    tech = pred.get("technical_solution")
    if tech and not full:
        blob = json.dumps(out, ensure_ascii=False).lower()
        pieces = [tech.get("root_cause_hypothesis", "")] + list(tech.get("fix_steps", []))
        if any(p and p.strip().lower() in blob for p in pieces):
            return _safe_minimal(pred, role)
    return out