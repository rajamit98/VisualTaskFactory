"""Deterministic answer parsing and scoring."""
import re

def normalize(text):
    return re.sub(r"[^a-z0-9]", "", str(text).lower())

def score(task, raw):
    raw = raw or ""
    if task["answer_type"] == "int":
        nums = re.findall(r"-?\d+", raw)
        pred = nums[0] if nums else None
        return {"pred": pred, "correct": pred is not None and int(pred) == int(task["answer"])}
    # label: exact match after normalisation, else the only option mentioned in the text
    n = normalize(raw)
    opts = task.get("options") or [task["answer"]]
    if n in [normalize(o) for o in opts]:
        pred = next(o for o in opts if normalize(o) == n)
    else:
        hits = [o for o in opts if re.search(rf"\b{re.escape(o.lower())}\b", raw.lower())]
        pred = hits[0] if len(hits) == 1 else None
    return {"pred": pred, "correct": pred is not None and normalize(pred) == normalize(task["answer"])}
