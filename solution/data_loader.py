import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MODULES = ["finance", "inventory", "sales", "procurement", "hr_payroll"]


def load_past_tickets(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def load_module_notes(modules_dir=None):
    """One document per module note, id like MOD-FINANCE."""
    modules_dir = Path(modules_dir) if modules_dir else ROOT / "data" / "modules"
    notes = []
    for name in MODULES:
        p = modules_dir / f"{name}.txt"
        if p.exists():
            text = p.read_text(encoding="utf-8")
            notes.append({"id": f"MOD-{name.upper()}", "module": name, "text": text})
    return notes


def ticket_text(t):
    parts = [t.get("subject") or "", t.get("description") or "", t.get("attachments_text") or ""]
    return " ".join(p for p in parts if p)


def extract_error_codes(text):
    return sorted(set(re.findall(r"\b[A-Z]{2,5}(?:-[A-Z0-9]{2,6})+\b", text)))
