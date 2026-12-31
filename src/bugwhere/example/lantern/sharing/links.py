"""Private links that open one album for a week."""
import secrets
import time

WEEK = 7 * 24 * 3600


def make_link(album, links):
    key = secrets.token_urlsafe(16)
    links[key] = (album.name, time.time() + WEEK)
    return f"/shared/{key}"


def open_link(key, links):
    name, ends = links.get(key, (None, 0))
    return name if time.time() < ends else None
