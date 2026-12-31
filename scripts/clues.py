"""Work out the clues for every report of the design or the test projects.

Each report is matched against the project as it was just before the fix. Old
files are read out of git as text. None of the old code is run.
Usage: clues.py design|test [processes]
"""
import collections, concurrent.futures, hashlib, json, pathlib, pickle, subprocess, sys, time

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from bugwhere import project, rank, report

MOST = 30           # reports taken from one project
KIND = {".py"}


def git(repo, *args, data=None):
    p = subprocess.run([*project.GIT, "-c", "core.quotePath=false", f"--git-dir={repo}", *args], input=data, capture_output=True)
    return p.stdout if p.returncode == 0 else None


def snapshot(repo, sha, cache):
    tree = git(repo, "ls-tree", "-r", "-l", "-z", sha)
    if tree is None:
        return None
    want = {}
    for row in tree.decode("utf-8", "replace").split("\0"):
        if row:
            meta, path = row.split("\t", 1)
            mode, kind, blob, size = meta.split()
            if kind == "blob" and mode != "120000" and int(size) <= project.MAX_BYTES and project.wanted(path, kinds=KIND):
                want[path] = blob
    for old in [b for b in cache if b not in set(want.values())] if len(cache) > 4 * len(want) + 500 else []:
        del cache[old]
    need = sorted({b for b in want.values() if b not in cache})
    raw = git(repo, "cat-file", "--batch", data="\n".join(need).encode() + b"\n") if need else b""
    at = 0
    for b in need:
        end = raw.index(b"\n", at)
        size = int(raw[at:end].split()[2])
        cache[b] = project.digest(raw[end + 1:end + 1 + size].decode("utf-8", "replace"))
        at = end + 2 + size
    return {p: cache[b] for p, b in want.items()}


def one_project(job):
    name, rows = job
    t = time.time()
    repo = ROOT / "data/repos" / (name.replace("/", "__") + ".git")
    out, left, cache = [], collections.Counter(), {}
    first = {}
    for r in rows:
        first.setdefault(r["issue_url"], r)
    rows = sorted(first.values(), key=lambda r: hashlib.sha256(r["issue_url"].encode()).hexdigest())
    dated = []
    for r in rows:
        when = git(repo, "show", "-s", "--format=%ct", r["base_sha"] + "^{commit}")
        if when is None:
            left["old version not in the repository"] += 1
        else:
            dated.append((int(when.split()[-1]), r))
    for when, r in sorted(dated[:MOST], key=lambda d: d[0]):
        files = snapshot(repo, r["base_sha"], cache)
        fixed = [f for f in __import__("ast").literal_eval(r["changed_files"]) if f in files]
        if not fixed:
            left["fix touched only tests or new files"] += 1
            continue
        number = r["issue_url"].rsplit("/", 1)[1]
        log = git(repo, "log", "--no-merges", "--no-renames", "-n3000", "--name-only", "--format=%x01%ct%x02%B%x03", r["base_sha"], "--")
        past = project.parse_log(log.decode("utf-8", "replace"))
        # A past commit that names this very report is an earlier try at the fix. A user would not have it.
        kept = [c for c in past if not __import__("re").search(rf"(?:#|issues/|GH-){number}\b", c.message)]
        left["past commits naming the report, removed"] += len(past) - len(kept)
        rep = report.read(r["issue_title"] or "", r["issue_body"] or "")
        paths, values, _, _, _ = rank.clues(rep, files, kept)
        out.append({"id": r["id"], "paths": paths, "clues": [values[c] for c in rank.CLUES], "fixed": [paths.index(f) for f in fixed],
                    "named": any(pathlib.PurePosixPath(f).name in (r["issue_title"] or "") + (r["issue_body"] or "") for f in fixed)})
    return name, out, dict(left), round(time.time() - t)


if __name__ == "__main__":
    import pyarrow.parquet as pq
    part = sys.argv[1]
    names = json.loads((ROOT / "data/projects.json").read_text())[part]
    done_dir = ROOT / "data" / f"clues-{part}"
    done_dir.mkdir(exist_ok=True)
    rows = collections.defaultdict(list)
    for r in pq.read_table(ROOT / "data/lists/py-dev.parquet").to_pylist():
        rows[f"{r['repo_owner']}/{r['repo_name']}"].append(r)
    jobs = [(n, rows[n]) for n in names if not (done_dir / (n.replace("/", "__") + ".pkl")).exists()]
    with concurrent.futures.ProcessPoolExecutor(int(sys.argv[2]) if len(sys.argv) > 2 else 4, max_tasks_per_child=1) as pool:
        for f in concurrent.futures.as_completed([pool.submit(one_project, j) for j in jobs]):
            name, out, left, took = f.result()
            (done_dir / (name.replace("/", "__") + ".pkl")).write_bytes(pickle.dumps((name, out, left)))
            print(name, len(out), "reports", left, took, "s", flush=True)
