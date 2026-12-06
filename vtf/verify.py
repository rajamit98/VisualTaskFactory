"""Independent pixel-level verification.

The verifier never reads the generator's answer. It re-derives the answer from
the rendered PNG alone using colour segmentation (plus render_meta: which colour
belongs to which label), then checks it equals the stored ground truth. A task is
only accepted into the benchmark if both agree.
"""
import numpy as np
from PIL import Image
from scipy import ndimage

def _rgb(hexc):
    hexc = hexc.lstrip("#"); return np.array([int(hexc[i:i + 2], 16) for i in (0, 2, 4)])

def _mask(img, hexc, tol=40):
    return np.abs(img.astype(int) - _rgb(hexc)).sum(axis=2) < tol

def derive_answer(task, image_path):
    img = np.array(Image.open(image_path).convert("RGB"))
    m = task["render_meta"]; kind = m["kind"]
    if kind == "bars":
        heights = []
        for c in m["colors"]:
            ys = np.where(_mask(img, c).any(axis=1))[0]
            heights.append(ys.max() - ys.min() + 1 if len(ys) else 0)
        if "compare" in m:
            a, b = m["compare"]; return "yes" if heights[a] > heights[b] else "no"
        return m["labels"][int(np.argmax(heights))]
    if kind == "pie":
        areas = [_mask(img, c).sum() for c in m["colors"]]
        return m["labels"][int(np.argmax(areas))]
    if kind == "line":
        lab, n = ndimage.label(_mask(img, m["marker_color"], 60))
        cents = ndimage.center_of_mass(np.ones_like(lab), lab, range(1, n + 1))
        sizes = ndimage.sum(np.ones_like(lab), lab, range(1, n + 1))
        pts = [c for c, s in zip(cents, sizes) if s > 20]           # ignore title/legend specks
        pts.sort(key=lambda c: c[1])                                 # left -> right
        if len(pts) != len(m["labels"]):
            return None
        return m["labels"][int(np.argmin([c[0] for c in pts]))]       # smallest y = highest
    if kind == "circles":
        mask = _mask(img, m["target_hex"], 60)
        lab, n = ndimage.label(mask)
        count = 0
        for i, sl in enumerate(ndimage.find_objects(lab), start=1):
            region = lab[sl] == i; area = region.sum()
            if area < 30: continue
            fill = area / region.size           # circle ~0.785, square ~1.0
            if fill < 0.9: count += 1
        return str(count)
    raise ValueError(kind)

def verify(task, image_path):
    derived = derive_answer(task, image_path)
    return {"derived": derived, "ok": derived is not None and str(derived).lower() == str(task["answer"]).lower()}
