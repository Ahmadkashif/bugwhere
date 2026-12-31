"""Fit the weights on the design projects, or score the test projects once.
Usage: score.py design | fit | test"""
import json, pathlib, pickle, random, sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from bugwhere.rank import CLUES

C = {c: i for i, c in enumerate(CLUES)}


def load(part):
    out = {}
    for f in sorted((ROOT / f"data/clues-{part}").glob("*.pkl")):
        name, reports, left = pickle.loads(f.read_bytes())      # written by our own clues.py
        for r in reports:
            r["X"] = np.array(r["clues"]).T
        out[name] = (reports, left)
    return out


def fit(data, pull=0.002, steps=1500, only=None):
    """One choice among all files for each report (a softmax), weights never below zero."""
    mask = np.array([1.0 if only is None or c in only else 0.0 for c in CLUES])
    w = np.ones(len(CLUES)) * mask
    m = v = np.zeros(len(CLUES))
    rows = [(r["X"], r["fixed"], 1 / len(rs) / len(data)) for rs, _ in data.values() for r in rs]
    for t in range(1, steps + 1):
        g = pull * w
        for X, y, k in rows:
            s = X @ w
            p = np.exp(s - s.max()); p /= p.sum()
            q = p[y] / p[y].sum()
            g = g + k * (p @ X - q @ X[y])
        m, v = 0.9 * m + 0.1 * g, 0.999 * v + 0.001 * g * g
        w = np.maximum(0, w - 0.1 * (0.1 if t > steps * .7 else 1) * (m / (1 - 0.9 ** t)) / (np.sqrt(v / (1 - 0.999 ** t)) + 1e-9)) * mask
    return w


RULES = {
    "words in the file": lambda X: X[:, C["text"]],
    "words in file and path": lambda X: X[:, C["text"]] + X[:, C["path"]],
    "named files first, then words": lambda X: 10 * np.maximum(X[:, C["named"]], X[:, C["trace"]]) + X[:, C["text"]],
    "named files first, then best block": lambda X: 10 * np.maximum(X[:, C["named"]], X[:, C["trace"]]) + X[:, C["block"]],
}


def place(score, fixed):
    """Best place of a fixed file. Ties count against the method."""
    return min(int((score > score[f]).sum() + (score == score[f]).sum()) for f in fixed)


def places(data, rules):
    return {n: {k: [place(rule(r["X"]), r["fixed"]) for r in rs] for k, rule in rules(n).items()} for n, (rs, _) in data.items()}


def share(got, method, top, keep=None):
    """Mean over projects of the share of reports with a fixed file in the first `top`."""
    v = [np.mean([p <= top for i, p in enumerate(m[method]) if keep is None or keep[n][i]]) for n, m in got.items() if keep is None or any(keep[n])]
    return float(np.mean(v)), len(v)


def gap(got, a, b, top, seed=1):
    rnd, names = random.Random(seed), list(got)
    d = {n: (np.array(got[n][a]) <= top).astype(float) - (np.array(got[n][b]) <= top) for n in names}
    boot = []
    for _ in range(4000):
        boot.append(np.mean([np.mean(rnd.choices(d[n].tolist(), k=len(d[n]))) for n in rnd.choices(names, k=len(names))]))
    return [round(100 * float(x), 1) for x in (np.mean([d[n].mean() for n in names]), *np.percentile(boot, [2.5, 97.5]))]


def table(got, data):
    named = {n: [r["named"] for r in rs] for n, (rs, _) in data.items()}
    not_named = {n: [not x for x in v] for n, v in named.items()}
    out = {}
    for m in next(iter(got.values())):
        out[m] = {str(t): round(100 * share(got, m, t)[0], 1) for t in (1, 3, 5, 10)}
        out[m]["5, file named in report"] = round(100 * share(got, m, 5, named)[0], 1)
        out[m]["5, not named"] = round(100 * share(got, m, 5, not_named)[0], 1)
    return out


if __name__ == "__main__":
    what = sys.argv[1]
    data = load("test" if what == "test" else "design")
    n = sum(len(rs) for rs, _ in data.values())
    print(len(data), "projects", n, "reports, files per snapshot median", np.median([len(r["paths"]) for rs, _ in data.values() for r in rs]))
    if what == "design":
        held = {k: fit({a: b for a, b in data.items() if a != k}) for k in data}
        got = places(data, lambda k: {"bugwhere": lambda X: X @ held[k], "all clues, equal weights": lambda X: X.sum(1), **RULES,
                                      **{f"only {c}": (lambda X, c=c: X[:, C[c]]) for c in CLUES}})
        for m, v in table(got, data).items():
            print(f"{m:32}", v)
        print("lead", {m: gap(got, "bugwhere", m, 5) for m in RULES}, dict(zip(CLUES, fit(data).round(2))))
        (ROOT / "study/design.json").write_text(json.dumps({"projects": len(data), "reports": n, "table": table(got, data)}, indent=1))
    if what == "fit":
        w = fit(data)
        (ROOT / "src/bugwhere/model.json").write_text(json.dumps({"projects": sorted(data), "reports": n, "weights": {c: round(float(x), 3) for c, x in zip(CLUES, w)}}, indent=1) + "\n")
        print((ROOT / "src/bugwhere/model.json").read_text())
    if what == "test":
        model = json.loads((ROOT / "src/bugwhere/model.json").read_text())["weights"]
        w = np.array([model[c] for c in CLUES])
        got = places(data, lambda k: {"bugwhere": lambda X: X @ w, **RULES})
        t = table(got, data)
        chance = []
        for rs, _ in data.values():
            for r in rs:
                s = r["X"] @ w; p = np.exp(s - s.max()); p /= p.sum()
                top = np.argsort(-s)[:5]; chance.append((float(p[top].sum()), bool(set(top.tolist()) & set(r["fixed"]))))
        chance.sort()
        res = {"projects": len(data), "reports": n, "named": sum(r["named"] for rs, _ in data.values() for r in rs), "files_median": float(np.median([len(r["paths"]) for rs, _ in data.values() for r in rs])),
               "table": t, "lead_top5": {m: gap(got, "bugwhere", m, 5) for m in RULES}, "lead_top1": {m: gap(got, "bugwhere", m, 1) for m in RULES},
               "by_project": {k: {"reports": len(rs), "files": int(np.median([len(r["paths"]) for r in rs])), **{m: round(100 * float(np.mean([p <= 5 for p in got[k][m]])), 1) for m in got[k]}} for k, (rs, _) in data.items()},
               "left_out": {k: left for k, (_, left) in data.items()},
               "sureness": [{"said": round(100 * float(np.mean([c for c, _ in b])), 1), "right": round(100 * float(np.mean([y for _, y in b])), 1), "reports": len(b)} for b in np.array_split(np.array(chance, dtype=object), 4)]}
        for f in ("study/test.json", "src/bugwhere/results.json"):
            (ROOT / f).write_text(json.dumps(res, indent=1) + "\n")
        print(json.dumps(res, indent=1))
