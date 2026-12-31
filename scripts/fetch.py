"""Pick projects by a fixed rule and clone them, one at a time, into data/repos.

The rule: projects with at least 10 bug reports, in the order of the SHA-256 of
their names. An even last hash digit means "design", an odd one means "test".
The first 9 design and first 14 test projects that clone within 150 seconds are
kept. Four projects were looked at before this rule existed, so they are always
design projects.
"""
import collections, hashlib, json, pathlib, shutil, subprocess, sys, time

import pyarrow.parquet as pq

ROOT = pathlib.Path(__file__).resolve().parent.parent
SEEN = ["iterative/dvc", "pre-commit/pre-commit", "aws/chalice", "tweepy/tweepy"]
WANT = {"design": 9, "test": 14}
BUDGET = float(sys.argv[1]) if len(sys.argv) > 1 else 540

rows = pq.read_table(ROOT / "data/lists/py-dev.parquet").to_pylist()
count = collections.Counter(f"{r['repo_owner']}/{r['repo_name']}" for r in rows)
state_file = ROOT / "data/projects.json"
state = json.loads(state_file.read_text()) if state_file.exists() else {"design": [], "test": [], "skipped": {}}
digest = lambda n: hashlib.sha256(n.encode()).hexdigest()
order = sorted((n for n, c in count.items() if c >= 10 and n not in SEEN), key=digest)
queue = [(n, "design") for n in SEEN] + [(n, "test" if int(digest(n)[-1], 16) % 2 else "design") for n in order]

began = time.time()
for name, part in queue:
    if name in state[part] or name in state["skipped"]:
        continue
    if name not in SEEN and len([n for n in state[part] if n not in SEEN]) >= WANT[part]:
        continue
    if time.time() - began > BUDGET - 155:
        print("time budget reached, run again")
        break
    dest = ROOT / "data/repos" / (name.replace("/", "__") + ".git")
    shutil.rmtree(dest, ignore_errors=True)
    t = time.time()
    try:
        p = subprocess.run(["git", "-c", "credential.helper=", "clone", "--quiet", "--bare", f"https://github.com/{name}.git", str(dest)],
                           timeout=150, capture_output=True, text=True, env={"PATH": "/usr/bin:/bin", "GIT_TERMINAL_PROMPT": "0", "HOME": "/nonexistent"})
        why = None if p.returncode == 0 else p.stderr.strip()[-200:]
    except subprocess.TimeoutExpired:
        why = "took longer than 150 seconds"
    if why and ("403" in why or "429" in why):
        sys.exit(f"refused, stopping: {why}")
    if why:
        shutil.rmtree(dest, ignore_errors=True)
        state["skipped"][name] = why
    else:
        state[part].append(name)
    state_file.write_text(json.dumps(state, indent=1))
    print(part, name, count[name], why or "ok", round(time.time() - t), "s", flush=True)
    time.sleep(1)
print({k: len(v) for k, v in state.items()})
