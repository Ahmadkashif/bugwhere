"""Read a project's code files, from a folder or from one commit in its history."""
import collections
import dataclasses
import os
import pathlib
import re
import subprocess

from .words import words

CODE = {".py", ".pyi", ".js", ".jsx", ".ts", ".tsx", ".go", ".java", ".kt", ".rb", ".rs", ".c", ".h", ".cc", ".cpp", ".hpp",
        ".cs", ".php", ".swift", ".scala"}
SKIP = {"node_modules", "venv", "env", "build", "dist", "target", "vendor", "site-packages", "__pycache__"}
BLOCK = 40          # lines in one block
MAX_BYTES = 1_000_000
# Switch off settings that could start another program while git only reads.
GIT = ["git", "--no-pager", "-c", "log.showSignature=false", "-c", "core.fsmonitor=false", "-c", "core.hooksPath=/dev/null"]


def is_test(path):
    parts = path.lower().split("/")
    name = parts[-1]
    return (any(p in ("test", "tests", "testing", "__tests__", "spec") for p in parts[:-1]) or name.startswith(("test_", "conftest."))
            or re.search(r"(_test|_tests|\.test|\.spec|^tests?)\.\w+$", name) is not None)


@dataclasses.dataclass
class Code:
    """What we keep about one file's text."""
    bag: collections.Counter
    length: int
    blocks: list      # one Counter for every BLOCK lines
    lines: int


def digest(text):
    lines = text.split("\n")
    blocks = [collections.Counter(words("\n".join(lines[i:i + BLOCK]))) for i in range(0, len(lines), BLOCK)]
    bag = collections.Counter()
    for b in blocks:
        bag.update(b)
    return Code(bag, sum(bag.values()), blocks, len(text.rstrip("\n").split("\n")))


def wanted(path, tests=False, kinds=CODE):
    return os.path.splitext(path)[1].lower() in kinds and (tests or not is_test(path))


def from_folder(root, tests=False):
    """{path: Code} for a folder on disk. Links are not followed."""
    root = pathlib.Path(root)
    out = {}
    for here, dirs, names in os.walk(root):
        dirs[:] = sorted(d for d in dirs if d not in SKIP and not d.startswith("."))
        for n in sorted(names):
            full = pathlib.Path(here, n)
            path = full.relative_to(root).as_posix()
            if wanted(path, tests) and full.is_file() and not full.is_symlink() and full.stat().st_size <= MAX_BYTES:
                out[path] = digest(full.read_text("utf-8", "replace"))
    return out


@dataclasses.dataclass
class Change:
    """One past commit."""
    when: int
    message: str
    files: list


def parse_log(text):
    out = []
    for part in text.split("\x01")[1:]:
        when, _, rest = part.partition("\x02")
        message, _, files = rest.partition("\x03")
        out.append(Change(int(when), message.strip(), [f for f in files.strip().split("\n") if f]))
    return out


def history(root, commit="HEAD", limit=3000):
    """Past commits, newest first. Empty when the folder has no git history."""
    try:
        p = subprocess.run([*GIT, "-c", "core.quotePath=false", "-C", str(root), "log", "--no-merges", "--no-renames", "--no-ext-diff",
                            f"-n{limit}", "--relative", "--name-only", "--format=%x01%ct%x02%B%x03", commit, "--"], capture_output=True, timeout=120)
    except (OSError, subprocess.TimeoutExpired):
        return []
    return parse_log(p.stdout.decode("utf-8", "replace")) if p.returncode == 0 else []
