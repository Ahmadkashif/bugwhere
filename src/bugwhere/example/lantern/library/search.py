"""Find photos by word, place, date or colour."""


def search(photos, text):
    wanted = text.lower().split()
    return [p for p in photos if all(any(w in tag.lower() for tag in p.tags) for w in wanted)]


def between(photos, first, last):
    return [p for p in photos if first <= p.taken <= last]
