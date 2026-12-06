"""Task generators. Every task is fully determined by (family, seed, difficulty).

Each generator renders an image with matplotlib and returns ground truth derived
from the generating parameters, plus `render_meta` that the independent pixel
verifier uses (colours, label order). Ground truth never comes from a model.
"""
import hashlib, json, random, string
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

# Distinct, verifier-friendly colours (no anti-aliasing confusion between them)
PALETTE = ["#e6194b", "#3cb44b", "#4363d8", "#f58231", "#911eb4",
           "#42d4f4", "#f032e6", "#9a6324", "#800000", "#000075"]
COLOR_NAMES = {"#e6194b": "red", "#3cb44b": "green", "#4363d8": "blue",
               "#f58231": "orange", "#911eb4": "purple"}
WORDS = ["Apex", "Birch", "Cobalt", "Delta", "Ember", "Fjord", "Garnet", "Harbor",
         "Indigo", "Jasper", "Kestrel", "Lotus", "Maple", "Nimbus", "Onyx", "Pine",
         "Quartz", "Raven", "Sierra", "Tundra"]
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

DIFF = {  # items, min gap between top-2 values (as fraction), distractors
    "easy":   {"n": (3, 4), "gap": 0.25, "grid": False, "rot": 0},
    "medium": {"n": (5, 7), "gap": 0.10, "grid": True,  "rot": 30},
    "hard":   {"n": (8, 10), "gap": 0.03, "grid": True, "rot": 60},
}

def _fig(size=(6, 4)):
    fig, ax = plt.subplots(figsize=size, dpi=100)
    return fig, ax

def _save(fig, path):
    fig.savefig(path, dpi=100)
    plt.close(fig)
    return hashlib.sha256(open(path, "rb").read()).hexdigest()

def _values_with_gap(rng, n, gap, lo=10, hi=100):
    """n distinct ints; the max beats the runner-up by >= gap*max (difficulty knob)."""
    while True:
        vals = [rng.randint(lo, hi) for _ in range(n)]
        s = sorted(vals, reverse=True)
        if len(set(vals)) == n and s[0] - s[1] >= max(1, gap * s[0]) and \
           (gap > 0.05 or s[0] - s[1] <= 0.12 * s[0]):  # hard tasks must be close
            return vals

def bar_max(rng, diff, path):
    d = DIFF[diff]; n = rng.randint(*d["n"])
    labels = rng.sample(WORDS, n); vals = _values_with_gap(rng, n, d["gap"])
    colors = PALETTE[:n]
    fig, ax = _fig(); ax.bar(labels, vals, color=colors)
    if d["grid"]: ax.grid(axis="y", alpha=0.4)
    ax.tick_params(axis="x", labelrotation=d["rot"]); ax.set_title("Units sold by team"); fig.tight_layout()
    h = _save(fig, path)
    ans = labels[int(np.argmax(vals))]
    return dict(question="Which category has the tallest bar? Answer with the category name only.",
                answer=ans, answer_type="label", options=labels,
                params=dict(labels=labels, values=vals),
                render_meta=dict(kind="bars", colors=colors, labels=labels), image_sha256=h)

def bar_compare(rng, diff, path):
    d = DIFF[diff]; n = rng.randint(*d["n"])
    labels = rng.sample(WORDS, n); vals = _values_with_gap(rng, n, d["gap"])
    a, b = rng.sample(range(n), 2)
    if diff == "hard":  # pick the two closest bars
        order = np.argsort(vals); k = rng.randint(0, n - 2); a, b = int(order[k]), int(order[k + 1])
    colors = PALETTE[:n]
    fig, ax = _fig(); ax.bar(labels, vals, color=colors)
    if d["grid"]: ax.grid(axis="y", alpha=0.4)
    ax.tick_params(axis="x", labelrotation=d["rot"]); ax.set_title("Quarterly score"); fig.tight_layout()
    h = _save(fig, path)
    ans = "yes" if vals[a] > vals[b] else "no"
    return dict(question=f"Is the bar for {labels[a]} taller than the bar for {labels[b]}? Answer yes or no.",
                answer=ans, answer_type="label", options=["yes", "no"],
                params=dict(labels=labels, values=vals, a=labels[a], b=labels[b]),
                render_meta=dict(kind="bars", colors=colors, labels=labels, compare=[a, b]), image_sha256=h)

def line_peak(rng, diff, path):
    d = DIFF[diff]; n = {"easy": 6, "medium": 9, "hard": 12}[diff]
    months = MONTHS[:n]; vals = _values_with_gap(rng, n, d["gap"], 20, 95)
    fig, ax = _fig()
    ax.plot(months, vals, color="#4363d8", linewidth=2)
    ax.plot(months, vals, "o", color="#e6194b", markersize=7)
    if diff == "hard":  # distractor series in grey
        ax.plot(months, [rng.randint(20, 95) for _ in months], color="#aaaaaa", linestyle="--", label="Last year")
        ax.legend(loc="lower right")
    if d["grid"]: ax.grid(alpha=0.4)
    ax.set_title("Monthly visitors (thousands)"); fig.tight_layout()
    h = _save(fig, path)
    return dict(question="In which month does the solid line with red markers reach its highest point? Answer with the month abbreviation only.",
                answer=months[int(np.argmax(vals))], answer_type="label", options=months,
                params=dict(labels=months, values=vals),
                render_meta=dict(kind="line", marker_color="#e6194b", labels=months), image_sha256=h)

def pie_largest(rng, diff, path):
    d = DIFF[diff]; n = rng.randint(*d["n"])
    labels = rng.sample(WORDS, n); vals = _values_with_gap(rng, n, d["gap"], 5, 60)
    colors = PALETTE[:n]
    fig, ax = _fig((5, 5))
    ax.pie(vals, labels=labels, colors=colors, startangle=rng.randint(0, 359),
           wedgeprops=dict(linewidth=0))
    ax.set_title("Market share"); fig.tight_layout()
    h = _save(fig, path)
    return dict(question="Which segment of the pie chart is the largest? Answer with the segment label only.",
                answer=labels[int(np.argmax(vals))], answer_type="label", options=labels,
                params=dict(labels=labels, values=vals),
                render_meta=dict(kind="pie", colors=colors, labels=labels), image_sha256=h)

def shape_count(rng, diff, path):
    target_hex = rng.choice(list(COLOR_NAMES)); target = COLOR_NAMES[target_hex]
    n_t = {"easy": (1, 4), "medium": (4, 8), "hard": (8, 14)}[diff]
    n_d = {"easy": 3, "medium": 8, "hard": 16}[diff]
    k = rng.randint(*n_t)
    fig, ax = _fig((5, 5)); ax.set_xlim(0, 100); ax.set_ylim(0, 100); ax.set_aspect("equal"); ax.axis("off")
    placed = []
    def spot(r):
        for _ in range(500):
            x, y = rng.uniform(r + 2, 98 - r), rng.uniform(r + 2, 98 - r)
            if all((x - px) ** 2 + (y - py) ** 2 > (r + pr + 2) ** 2 for px, py, pr in placed):
                placed.append((x, y, r)); return x, y
        raise RuntimeError("no space")
    for _ in range(k):
        r = rng.uniform(3, 6); x, y = spot(r); ax.add_patch(plt.Circle((x, y), r, color=target_hex))
    others = [c for c in COLOR_NAMES if c != target_hex]
    for _ in range(n_d):
        r = rng.uniform(3, 6); x, y = spot(r); c = rng.choice(others)
        if rng.random() < 0.5 or diff == "easy":
            ax.add_patch(plt.Circle((x, y), r, color=c))
        else:  # same colour, different shape is a harder distractor
            ax.add_patch(plt.Rectangle((x - r, y - r), 2 * r, 2 * r, color=target_hex if diff == "hard" and rng.random() < 0.5 else c))
    fig.tight_layout(); h = _save(fig, path)
    return dict(question=f"How many {target} circles are in the image? Squares do not count. Answer with a number only.",
                answer=str(k), answer_type="int", options=None,
                params=dict(target=target, count=k, distractors=n_d),
                render_meta=dict(kind="circles", target_hex=target_hex), image_sha256=h)

FAMILIES = {"bar_max": bar_max, "bar_compare": bar_compare, "line_peak": line_peak,
            "pie_largest": pie_largest, "shape_count": shape_count}
