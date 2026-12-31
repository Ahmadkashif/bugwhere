"""Score every file for one report. Each clue is a number from 0 to 1, and the
final score is their weighted sum. The weights are in model.json."""
import collections
import dataclasses
import json
import math
import pathlib

from .project import BLOCK
from .words import words

CLUES = ["text", "block", "title", "path", "named", "trace", "past", "busy"]
K, B = 1.2, 0.75
DAY = 86400


def weights():
    return json.loads(pathlib.Path(__file__).with_name("model.json").read_text())["weights"]


def bm25(query, bags, lengths, idf, average):
    """The usual word score (BM25) of each bag of words for the query."""
    out = []
    items = [(w, (1 + math.log(c)) * idf[w]) for w, c in query.items() if idf.get(w)]
    for bag, n in zip(bags, lengths):
        norm = K * (1 - B + B * n / average)
        out.append(sum(q * bag[w] * (K + 1) / (bag[w] + norm) for w, q in items if w in bag))
    return out


def rarity(query, bags):
    n = len(bags)
    out = {}
    for w in query:
        df = sum(w in b for b in bags)
        if df:
            out[w] = math.log(1 + (n - df + 0.5) / (df + 0.5))
    return out


def scaled(values):
    top = max(values, default=0)
    return [v / top for v in values] if top > 0 else [0.0] * len(values)


def same_file(asked, path):
    """How well a path in a report fits a project file: 1 for a full match, less when only the end fits."""
    a, p = asked.strip("./").split("/"), path.split("/")
    n = 0
    while n < min(len(a), len(p)) and a[-1 - n] == p[-1 - n]:
        n += 1
    if n == 0:
        return 0.0
    if n == len(p) or n >= 3:
        return 1.0
    if n == len(a):             # everything written in the report fits
        return 0.8 if n > 1 or a[-1] not in ("__init__.py", "utils.py", "main.py", "setup.py") else 0.2
    return 0.5 if n == 2 else 0.1


def spread(values):
    """Share a match between equally good files, so that a common file name counts less."""
    top = max(values, default=0)
    if top <= 0:
        return [0.0] * len(values)
    ties = sum(v == top for v in values)
    return [v / math.sqrt(ties) if v == top else v / 4 for v in values]


def named_files(report, paths):
    out = [0.0] * len(paths)
    asked = {p for p, _ in report.paths}
    for a in asked:
        for i, v in enumerate(spread([same_file(a, p) for p in paths])):
            out[i] = max(out[i], v)
    dotted = {}
    for i, p in enumerate(paths):
        mod = p.rsplit(".", 1)[0].removesuffix("/__init__").split("/")
        for k in range(len(mod) - 1):           # needs at least two parts: pkg.module
            dotted.setdefault(".".join(mod[k:]), []).append(i)
    for d in report.dotted:
        parts = d.split(".")
        for end in range(len(parts), 1, -1):
            hit = dotted.get(".".join(parts[:end]))
            if hit:
                for i in hit:
                    out[i] = max(out[i], 0.8 / math.sqrt(len(hit)))
                break
    return out


def trace_files(report, paths):
    """The last project file in an error trace counts most."""
    out = [0.0] * len(paths)
    strength = 1.0
    for asked, _, _ in reversed(report.frames):
        fits = [same_file(asked, p) for p in paths]
        if max(fits, default=0) < 0.5 or "site-packages" in asked and max(fits) < 1:
            continue
        fresh = False
        for i, v in enumerate(spread(fits)):
            if v >= 0.4 and out[i] == 0:
                out[i], fresh = v * strength, True
        if fresh:
            strength *= 0.7
    return out


@dataclasses.dataclass
class Past:
    similar: list
    busy: list
    source: dict       # file index -> (score, Change)


def past_work(report, paths, changes, now=None):
    """Which files did similar commits change, and which files change a lot lately?"""
    index = {p: i for i, p in enumerate(paths)}
    similar, busy, source = [0.0] * len(paths), [0.0] * len(paths), {}
    if not changes:
        return Past(similar, busy, source)
    now = now or changes[0].when
    bags = [collections.Counter(words(c.message[:2000])) for c in changes]
    lengths = [sum(b.values()) for b in bags]
    idf = rarity(report.all_words, bags)
    scores = bm25(report.all_words, bags, lengths, idf, max(1, sum(lengths) / len(lengths)))
    for c, s in zip(changes, scores):
        hit = [index[f] for f in c.files if f in index]
        if not hit or len(c.files) > 30:
            continue
        for i in hit:
            busy[i] += math.exp(-(now - c.when) / (90 * DAY)) / math.sqrt(len(hit))
            v = s / math.sqrt(len(hit))
            similar[i] += v * v
            if v > source.get(i, (0,))[0]:
                source[i] = (v, c)
    return Past([math.sqrt(v) for v in similar], [math.log1p(v) for v in busy], source)


@dataclasses.dataclass
class Found:
    path: str
    score: float
    chance: float
    clues: dict
    words: list
    lines: tuple
    change: object


def clues(report, files, changes=()):
    """{clue: [value for each file]}, the best block of each file, and the past work."""
    paths = list(files)
    codes = [files[p] for p in paths]
    bags = [c.bag for c in codes]
    lengths = [c.length for c in codes]
    average = max(1, sum(lengths) / max(1, len(lengths)))
    idf = rarity(report.all_words, bags)
    text = bm25(report.all_words, bags, lengths, idf, average)
    title = bm25(report.title_words, bags, lengths, idf, average)
    best, where = [], []
    flat = [(b, sum(b.values())) for c in codes for b in c.blocks]
    block_average = max(1, sum(n for _, n in flat) / max(1, len(flat)))
    every = bm25(report.all_words, [b for b, _ in flat], [n for _, n in flat], idf, block_average)
    at = 0
    for c in codes:
        part = every[at:at + len(c.blocks)]
        at += len(c.blocks)
        k = max(range(len(part)), key=part.__getitem__) if part else 0
        best.append(part[k] if part else 0.0)
        where.append(k)
    path_bags = [collections.Counter(set(words(p.rsplit(".", 1)[0]))) for p in paths]
    path_idf = rarity(report.all_words, path_bags)
    path = [sum(path_idf.get(w, 0) for w in b) for b in path_bags]
    past = past_work(report, paths, list(changes))
    values = {"text": scaled(text), "block": scaled(best), "title": scaled(title), "path": scaled(path),
              "named": named_files(report, paths), "trace": trace_files(report, paths), "past": scaled(past.similar), "busy": scaled(past.busy)}
    return paths, values, where, idf, past


def rank(report, files, changes=(), top=10, model=None):
    if not files:
        return []
    model = model or weights()
    paths, values, where, idf, past = clues(report, files, changes)
    score = [sum(model[c] * values[c][i] for c in CLUES) for i in range(len(paths))]
    high = max(score)
    total = sum(math.exp(s - high) for s in score)
    out = []
    for i in sorted(range(len(paths)), key=lambda i: (-score[i], paths[i]))[:top]:
        code = files[paths[i]]
        block = code.blocks[where[i]] if code.blocks else {}
        shown = sorted((w for w in report.all_words if w in block and idf.get(w)), key=lambda w: -idf[w] * (1 + math.log(report.all_words[w])))[:5]
        out.append(Found(paths[i], score[i], math.exp(score[i] - high) / total, {c: values[c][i] * model[c] for c in CLUES if values[c][i] * model[c] > 0},
                         shown, (where[i] * BLOCK + 1, min((where[i] + 1) * BLOCK, max(code.lines, where[i] * BLOCK + 1))), past.source.get(i, (0, None))[1]))
    return out
