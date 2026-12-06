"""Run: python -m pytest -q  (or python tests/test_vtf.py)"""
import json, os, random, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from vtf.generators import FAMILIES
from vtf.verify import verify
from vtf.scoring import score

def test_every_family_verifies_and_rejects_wrong_truth():
    d = tempfile.mkdtemp()
    for fam, gen in FAMILIES.items():
        for diff in ["easy", "medium", "hard"]:
            ok = 0
            for seed in range(5):  # the factory drops tasks the verifier can't confirm; most pass first try
                p = f"{d}/{fam}-{diff}-{seed}.png"; t = gen(random.Random(seed), diff, p)
                if verify(t, p)["ok"]: ok += 1; break
            assert ok, (fam, diff)
            bad = dict(t); bad["answer"] = "definitely-wrong" if t["answer_type"] == "label" else str(int(t["answer"]) + 1)
            assert not verify(bad, p)["ok"], f"verifier accepted a corrupted answer for {fam}"

def test_scoring():
    t = {"answer": "Maple", "answer_type": "label", "options": ["Maple", "Pine"]}
    assert score(t, "Maple")["correct"] and score(t, "The answer is **Maple**.")["correct"]
    assert not score(t, "Pine")["correct"] and score(t, "Maple or Pine")["pred"] is None
    t2 = {"answer": "7", "answer_type": "int", "options": None}
    assert score(t2, "There are 7 red circles")["correct"] and not score(t2, "8")["correct"]

if __name__ == "__main__":
    test_every_family_verifies_and_rejects_wrong_truth(); test_scoring(); print("all tests passed")
