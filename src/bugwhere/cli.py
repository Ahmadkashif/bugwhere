"""Command line."""
import argparse
import json
import pathlib
import sys

from . import page, project, rank, report


def example():
    """The made-up project, report and history used by the demo and the tests."""
    root = pathlib.Path(__file__).with_name("example")
    title, _, body = (root / "report.txt").read_text().partition("\n")
    now = 1_760_000_000
    past = [project.Change(now - c["days_ago"] * rank.DAY, c["message"], c["files"]) for c in json.loads((root / "history.json").read_text())]
    return root, title, body.strip(), past


def reasons(f):
    """Plain sentences for one file, strongest clue first."""
    out = []
    for clue in sorted(f.clues, key=f.clues.get, reverse=True):
        if clue in ("text", "block"):
            line = f"lines {f.lines[0]} to {f.lines[1]} share these words: {', '.join(f.words)}" if f.words else None
        elif clue == "past" and f.change:
            line = f'an earlier change like this touched it: "{f.change.message.splitlines()[0][:90]}"' if f.change.message else None
        elif clue in ("named", "trace", "path"):
            line = {"named": "the report names this file", "trace": "it is in the error trace", "path": "its path shares words with the report"}[clue]
        else:
            line = None
        if line and line not in out:
            out.append(line)
    return out[:3]


def show(found, total):
    if not found:
        return "No code files found. Is this the right folder?"
    lines = [f"Looked at {total} files. Best guesses first:", ""]
    for n, f in enumerate(found, 1):
        lines.append(f"{n:2}. {f.path}  ({100 * f.chance:.0f}%)")
        lines += [f"      {r}" for r in reasons(f)]
    five = 100 * sum(f.chance for f in found[:5])
    lines += ["", f"Chance that the first {min(5, len(found))} hold it, as the tool sees it: {five:.0f}%."]
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="bugwhere", description="Paste a bug report, get the files where the bug probably is.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    f = sub.add_parser("find", help="rank a project's files for one bug report")
    f.add_argument("report", help="text file with the report, title on the first line, or - to paste it in")
    f.add_argument("--project", default=".", help="folder of the project (default: here)")
    f.add_argument("--top", type=int, default=5, help="how many files to show")
    f.add_argument("--tests", action="store_true", help="rank test files too")
    f.add_argument("--no-history", action="store_true", help="do not read past commits")
    f.add_argument("--json", action="store_true")
    d = sub.add_parser("demo", help="run on a made-up project and write demo/index.html")
    d.add_argument("--out", default="demo/index.html")
    a = ap.parse_args(argv)
    if a.cmd == "demo":
        root, title, body, past = example()
        files = project.from_folder(root)
        found = rank.rank(report.read(title, body), files, past, top=len(files))
        print(show(found[:5], len(files)))
        out = pathlib.Path(a.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(page.build(title, body, files, found, reasons, root), encoding="utf-8")
        print(f"\nThis project and report are made up. Page written to {out}")
        return 0
    if not pathlib.Path(a.project).is_dir():
        print(f"bugwhere: no such folder: {a.project}", file=sys.stderr)
        return 2
    try:
        text = sys.stdin.read() if a.report == "-" else pathlib.Path(a.report).read_text("utf-8", "replace")
    except OSError as e:
        print(f"bugwhere: cannot read the report: {e}", file=sys.stderr)
        return 2
    title, _, body = text.strip().partition("\n")
    rep = report.read(title, body)
    if not rep.all_words and not rep.paths and not rep.frames:
        print("bugwhere: the report has no words to search for", file=sys.stderr)
        return 2
    files = project.from_folder(a.project, a.tests)
    found = rank.rank(rep, files, [] if a.no_history else project.history(a.project), max(1, a.top))
    if a.json:
        print(json.dumps([{"path": f.path, "chance": round(f.chance, 4), "lines": f.lines, "reasons": reasons(f)} for f in found], indent=1))
    else:
        print(show(found, len(files)))
    return 0 if found else 1
