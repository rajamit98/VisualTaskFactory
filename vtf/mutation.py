"""Mutation testing: prove the verifier detects deliberately broken tasks.

M1 wrong-label : replace each task's ground truth with a different valid option (or count +/-1).
M2 image-tamper: edit the pixels so the true answer changes (erase one target circle,
                 shrink the winning bar / wedge / peak marker) while keeping the old label.
A mutant is "killed" when verify() rejects it. A good verifier kills ~100%.
"""
import json, os, random, tempfile
import numpy as np
from PIL import Image
from scipy import ndimage
from .verify import verify, _mask

def wrong_label(t, rng):
    m = dict(t)
    if t["answer_type"] == "int":
        m["answer"] = str(max(0, int(t["answer"]) + rng.choice([-1, 1])) if int(t["answer"]) > 0 else 1)
    else:
        opts = [o for o in (t.get("options") or ["yes", "no"]) if str(o).lower() != str(t["answer"]).lower()]
        m["answer"] = rng.choice(opts)
    return m

def tamper_image(t, src, dst):
    img = np.array(Image.open(src).convert("RGB")); meta = t["render_meta"]; k = meta["kind"]
    white = np.array([255, 255, 255], dtype=img.dtype)
    if k == "circles":
        lab, n = ndimage.label(_mask(img, meta["target_hex"], 60))
        for i, sl in enumerate(ndimage.find_objects(lab), 1):
            r = lab[sl] == i
            if r.sum() >= 30 and r.sum() / r.size < 0.9:
                img[sl][r] = white; break           # erase one target circle -> count drops by 1
    elif k in ("bars", "pie"):
        if "compare" in meta: idx = meta["compare"][0 if t["answer"] == "yes" else 1]
        else: idx = meta["labels"].index(t["answer"])
        mk = _mask(img, meta["colors"][idx])
        if k == "bars":
            ys = np.where(mk.any(axis=1))[0]
            if len(ys): cut = ys.min() + int(0.9 * (ys.max() - ys.min())); mk[cut:, :] = False; img[mk] = white
        else:
            img[mk] = white                           # remove winning wedge entirely
    elif k == "line":
        idx = meta["labels"].index(t["answer"])
        lab, n = ndimage.label(_mask(img, meta["marker_color"], 60))
        objs = [(sl, i) for i, sl in enumerate(ndimage.find_objects(lab), 1) if (lab[sl] == i).sum() > 20]
        objs.sort(key=lambda o: (o[0][1].start + o[0][1].stop))
        if idx < len(objs):
            sl, i = objs[idx]; r = lab[sl] == i; img[sl][r] = white   # delete the peak marker
    Image.fromarray(img).save(dst)

def run(out, seed=7):
    tasks = [json.loads(l) for l in open(f"{out}/tasks.jsonl")]; rng = random.Random(seed)
    tmp = tempfile.mkdtemp(); res = {"M1_wrong_label": [0, 0], "M2_image_tamper": [0, 0]}; by_family = {}
    for t in tasks:
        img = f"{out}/{t['image']}"
        killed1 = not verify(wrong_label(t, rng), img)["ok"]
        dst = os.path.join(tmp, os.path.basename(img)); tamper_image(t, img, dst)
        killed2 = not verify(t, dst)["ok"]
        for key, k in (("M1_wrong_label", killed1), ("M2_image_tamper", killed2)):
            res[key][0] += k; res[key][1] += 1
            f = by_family.setdefault(t["family"], {}).setdefault(key, [0, 0]); f[0] += k; f[1] += 1
    rep = {"mutants": {k: {"killed": a, "total": b, "kill_rate_pct": round(100 * a / b, 1)} for k, (a, b) in res.items()},
           "by_family": {fam: {k: f"{a}/{b}" for k, (a, b) in d.items()} for fam, d in by_family.items()}}
    json.dump(rep, open(f"{out}/mutation_report.json", "w"), indent=2); return rep
