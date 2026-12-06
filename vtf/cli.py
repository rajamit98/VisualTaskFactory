import argparse, collections, hashlib, json, math, os, random, sys, time
from .generators import FAMILIES, DIFF
from .verify import verify
from .models import get_model
from .scoring import score

def generate(out, n, seed, families=None):
    fams = families or list(FAMILIES); os.makedirs(f"{out}/images", exist_ok=True)
    tasks, rejected, i = [], [], 0
    while len(tasks) < n:
        fam = fams[i % len(fams)]; diff = list(DIFF)[(i // len(fams)) % 3]
        tseed = seed * 100003 + i; rng = random.Random(tseed)
        tid = f"{fam}-{diff}-{i:05d}"; path = f"{out}/images/{tid}.png"
        t = FAMILIES[fam](rng, diff, path)
        t.update(id=tid, family=fam, difficulty=diff, seed=tseed, image=f"images/{tid}.png")
        v = verify(t, path); t["verified"] = v["ok"]; t["verifier_answer"] = v["derived"]
        (tasks if v["ok"] else rejected).append(t)
        if not v["ok"]: os.remove(path)
        i += 1
    with open(f"{out}/tasks.jsonl", "w") as f:
        for t in tasks: f.write(json.dumps(t) + "\n")
    stats = dict(generated=i, accepted=len(tasks), rejected=len(rejected),
                 rejected_ids=[r["id"] for r in rejected], seed=seed)
    json.dump(stats, open(f"{out}/generation_stats.json", "w"), indent=2)
    return tasks, stats

def load(out): return [json.loads(l) for l in open(f"{out}/tasks.jsonl")]

def variation_report(tasks):
    by = collections.defaultdict(list)
    for t in tasks: by[t["family"]].append(t)
    rep = {"unique_images": len({t["image_sha256"] for t in tasks}), "total": len(tasks), "families": {}}
    for fam, ts in by.items():
        ans = collections.Counter(t["answer"] for t in ts)
        ent = -sum(c / len(ts) * math.log2(c / len(ts)) for c in ans.values())
        rep["families"][fam] = {"tasks": len(ts), "distinct_answers": len(ans),
                                "answer_entropy_bits": round(ent, 2),
                                "difficulties": dict(collections.Counter(t["difficulty"] for t in ts))}
    return rep

def cmd_generate(a):
    tasks, stats = generate(a.out, a.n, a.seed)
    var = variation_report(tasks); json.dump(var, open(f"{a.out}/variation.json", "w"), indent=2)
    print(json.dumps({**stats, "unique_images": var["unique_images"]}, indent=2))

def cmd_verify(a):
    tasks = load(a.out); bad = [t["id"] for t in tasks if not verify(t, f"{a.out}/{t['image']}")["ok"]]
    print(f"Re-verified {len(tasks)} tasks from pixels: {len(tasks) - len(bad)} OK, {len(bad)} mismatches {bad[:5]}")
    sys.exit(1 if bad else 0)

def cmd_determinism(a):
    tmp1, tmp2 = f"{a.out}_det1", f"{a.out}_det2"
    t1, _ = generate(tmp1, a.n, a.seed); t2, _ = generate(tmp2, a.n, a.seed)
    same = [x["image_sha256"] == y["image_sha256"] and x["answer"] == y["answer"] for x, y in zip(t1, t2)]
    t3, _ = generate(f"{a.out}_det3", a.n, a.seed + 1)
    overlap = len({t["image_sha256"] for t in t1} & {t["image_sha256"] for t in t3})
    res = {"same_seed_identical": f"{sum(same)}/{len(same)}", "different_seed_overlap": overlap}
    print(json.dumps(res, indent=2)); json.dump(res, open(f"{a.out}/determinism.json", "w"), indent=2)

def cmd_evaluate(a):
    from concurrent.futures import ThreadPoolExecutor
    tasks = load(a.out)[: a.limit or None]; model = get_model(a.model)
    def one(t):
        t0 = time.time(); raw = model.answer(f"{a.out}/{t['image']}", t["question"], t)
        s = score(t, raw)
        return dict(id=t["id"], family=t["family"], difficulty=t["difficulty"], truth=t["answer"],
                    raw=raw, pred=s["pred"], correct=s["correct"], latency_s=round(time.time() - t0, 2))
    workers = 1 if model.name == "random-baseline" else a.workers
    with ThreadPoolExecutor(workers) as ex: rows = list(ex.map(one, tasks))   # order preserved
    name = model.name.replace("/", "_")
    with open(f"{a.out}/results_{name}.jsonl", "w") as f:
        for r in rows: f.write(json.dumps(r) + "\n")
    rep = summarize(rows, model.name); json.dump(rep, open(f"{a.out}/report_{name}.json", "w"), indent=2)
    write_md(rep, f"{a.out}/report_{name}.md"); print(open(f"{a.out}/report_{name}.md").read())

def summarize(rows, name):
    def acc(rs): return round(100 * sum(r["correct"] for r in rs) / len(rs), 1) if rs else None
    fam = collections.defaultdict(list); dif = collections.defaultdict(list); cell = collections.defaultdict(list)
    for r in rows: fam[r["family"]].append(r); dif[r["difficulty"]].append(r); cell[(r["family"], r["difficulty"])].append(r)
    return {"model": name, "n": len(rows), "accuracy": acc(rows),
            "by_family": {k: acc(v) for k, v in fam.items()}, "by_difficulty": {k: acc(v) for k, v in dif.items()},
            "matrix": {f"{k[0]}|{k[1]}": acc(v) for k, v in cell.items()},
            "unparseable": sum(r["pred"] is None for r in rows),
            "failures": [r for r in rows if not r["correct"]][:15]}

def write_md(rep, path):
    fams = sorted(rep["by_family"]); difs = [d for d in ["easy", "medium", "hard"] if d in rep["by_difficulty"]]
    L = [f"# Results: {rep['model']}", "", f"Tasks: {rep['n']} | Overall accuracy: **{rep['accuracy']}%** | Unparseable answers: {rep['unparseable']}", "",
         "| Family | " + " | ".join(difs) + " | All |", "|---|" + "---|" * (len(difs) + 1)]
    for f in fams:
        L.append(f"| {f} | " + " | ".join(str(rep['matrix'].get(f'{f}|{d}', '-')) for d in difs) + f" | {rep['by_family'][f]} |")
    L += ["", "## Sample failures", "", "| id | truth | model said |", "|---|---|---|"]
    for r in rep["failures"][:10]: L.append(f"| {r['id']} | {r['truth']} | {str(r['raw'])[:60]} |")
    open(path, "w").write("\n".join(L) + "\n")

def cmd_mutation(a):
    from .mutation import run
    print(json.dumps(run(a.out), indent=2))

def main():
    p = argparse.ArgumentParser(prog="vtf", description="Visual Task Factory")
    s = p.add_subparsers(dest="cmd", required=True)
    g = s.add_parser("generate"); g.add_argument("--out", default="data"); g.add_argument("--n", type=int, default=150); g.add_argument("--seed", type=int, default=42); g.set_defaults(f=cmd_generate)
    v = s.add_parser("verify"); v.add_argument("--out", default="data"); v.set_defaults(f=cmd_verify)
    d = s.add_parser("determinism"); d.add_argument("--out", default="data"); d.add_argument("--n", type=int, default=30); d.add_argument("--seed", type=int, default=42); d.set_defaults(f=cmd_determinism)
    mu = s.add_parser("mutation"); mu.add_argument("--out", default="data"); mu.set_defaults(f=cmd_mutation)
    e = s.add_parser("evaluate"); e.add_argument("--out", default="data"); e.add_argument("--model", default="random"); e.add_argument("--limit", type=int, default=0); e.add_argument("--workers", type=int, default=6); e.set_defaults(f=cmd_evaluate)
    a = p.parse_args(); a.f(a)
