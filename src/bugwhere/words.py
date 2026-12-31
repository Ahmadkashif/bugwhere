"""Turn code and prose into the same plain words."""
import re

TOKEN = re.compile(r"[A-Za-z][A-Za-z0-9]*(?:_+[A-Za-z0-9]+)*")
PART = re.compile(r"[A-Z]+(?![a-z])|[A-Z]?[a-z]+")
STOP = frozenset("""a about after all also am an and any are as at be because been before being but by can cannot could did do does
doing done don for from get gets getting give got had has have having he her here his how i if in into is isn it its just let like
made make may me might more most my need no not now of on one only or other our out over please same see she should since so some
still such than that the their them then there these they thing this those to too try trying up us use used using very want was way
we were what when where which while who why will with without work working works would yes you your self none true false return def
import class if else elif try except raise issue bug expected behavior behaviour actual version steps reproduce description hi
hello thanks thank com http https www github python""".split())


def stem(w):
    """Drop a few common endings, so 'uploads' and 'uploading' meet 'upload'."""
    if len(w) > 5 and w.endswith("ing"):
        return w[:-3]
    if len(w) > 5 and w.endswith("ed"):
        return w[:-2]
    if len(w) > 4 and w.endswith("ies"):
        return w[:-3] + "y"
    if len(w) > 3 and w.endswith("s") and not w.endswith("ss"):
        return w[:-1]
    return w


def words(text):
    """All words in a text. A joined name gives itself and its parts."""
    out = []
    for m in TOKEN.finditer(text):
        t = m.group()
        parts = [p.lower() for p in PART.findall(t)]
        if len(parts) > 1:
            out.append(t.lower())
        for p in parts:
            if len(p) > 2 and p not in STOP:
                out.append(stem(p))
    return out
