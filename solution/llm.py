import json
import os
import re
import time

from dotenv import load_dotenv
from groq import Groq

load_dotenv()

MODEL = os.environ.get("GROQ_MODEL", "openai/gpt-oss-20b")
# Price in USD per 1 million tokens. CHECK these on Groq's pricing page and change if needed.
PRICE_IN = float(os.environ.get("PRICE_IN_PER_M", "0.075"))
PRICE_OUT = float(os.environ.get("PRICE_OUT_PER_M", "0.30"))

_client = None


def _get_client():
    global _client
    if _client is None:
        _client = Groq(api_key=os.environ["GROQ_API_KEY"])
    return _client


def _repair_json(text):
    """Fix bracket typos such as '}]' written where ']}' belongs."""
    out, stack = [], []
    in_str = esc = False
    for ch in text:
        if in_str:
            out.append(ch)
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == '"':
                in_str = False
        elif ch == '"':
            in_str = True
            out.append(ch)
        elif ch in "{[":
            stack.append(ch)
            out.append(ch)
        elif ch in "}]":
            if stack:
                out.append("}" if stack.pop() == "{" else "]")
        else:
            out.append(ch)
    if in_str:
        out.append('"')
    while stack:
        out.append("}" if stack.pop() == "{" else "]")
    return "".join(out)


def _parse_json(text):
    """Parse a JSON object, tolerating stray text, code fences and bracket typos."""
    text = text or ""
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end <= start:
        return None
    candidate = text[start:end + 1]
    for attempt in (candidate, _repair_json(candidate)):
        try:
            data = json.loads(attempt)
            if isinstance(data, dict):
                return data
        except Exception:
            pass
    return None


def _failed_generation(e):
    """When Groq rejects a reply as invalid JSON, the reply is inside the error."""
    body = getattr(e, "body", None)
    if isinstance(body, dict):
        inner = body.get("error", body)
        if isinstance(inner, dict):
            return inner.get("failed_generation")
    return None


def call_llm_json(system, user, retries=2):
    """Call the model, expect a JSON object back.
    Returns (data_or_None, telemetry). Never raises: failures come back as data=None."""
    start = time.perf_counter()
    tin = tout = 0
    data = None
    error = None
    for attempt in range(retries + 1):
        try:
            resp = _get_client().chat.completions.create(
                model=MODEL,
                messages=[
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
                response_format={"type": "json_object"},
                temperature=0 if attempt == 0 else 0.3,
                reasoning_effort="low",
            )
            if resp.usage:
                tin += resp.usage.prompt_tokens
                tout += resp.usage.completion_tokens
            data = _parse_json(resp.choices[0].message.content)
            if data is not None:
                error = None
                break
            error = "model did not return valid JSON"
        except Exception as e:
            error = str(e)
            if "429" in error or "rate_limit" in error:
                break  # retrying a rate limit only wastes requests
            data = _parse_json(_failed_generation(e))
            if data is not None:
                error = None  # recovered the answer from the rejected reply
                break
            time.sleep(1 + attempt)
    telemetry = {
        "latency_ms": round((time.perf_counter() - start) * 1000, 1),
        "input_tokens": tin,
        "output_tokens": tout,
        "cost_usd": round(tin * PRICE_IN / 1e6 + tout * PRICE_OUT / 1e6, 6),
        "model": MODEL,
    }
    if data is None:
        telemetry["error"] = error
    return data, telemetry