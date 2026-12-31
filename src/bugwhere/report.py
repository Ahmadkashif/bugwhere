"""Read a bug report: its words, the error traces in it, and the files it names."""
import collections
import dataclasses
import re

from .words import words

FRAME = re.compile(r'File "([^"\n]+)", line (\d+)(?:, in ([^\s<>]+|<\w+>))?')
PATHLIKE = re.compile(r"[\w.\-/\\]*[\w\-]+\.(?:py|pyi|js|jsx|ts|tsx|go|java|kt|rb|rs|c|h|cc|cpp|hpp|cs|php|swift|scala)\b(?:[#:]L?(\d+))?")
DOTTED = re.compile(r"\b[A-Za-z_]\w*(?:\.[A-Za-z_]\w*)+\b")


@dataclasses.dataclass
class Report:
    title: str
    body: str
    title_words: collections.Counter
    all_words: collections.Counter
    frames: list      # (path, line, function), in the order written
    paths: list       # (path, line or None)
    dotted: set


def read(title, body=""):
    text = f"{title}\n{body}"
    frames = [(p.replace("\\", "/"), int(n), f or "") for p, n, f in FRAME.findall(text)]
    rest = FRAME.sub(" ", text)
    paths = [(m.group().replace("\\", "/").split("#")[0].split(":")[0], int(m.group(1)) if m.group(1) else None)
             for m in PATHLIKE.finditer(rest)]
    return Report(title, body, collections.Counter(words(title)), collections.Counter(words(text)), frames, paths,
                  set(DOTTED.findall(rest)))
