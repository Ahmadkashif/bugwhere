"""The pages people see: albums, one photo, and the export window."""


def album_page(album):
    cells = "".join(f'<img src="/thumb/{p.id}" alt="{p.title}">' for p in album.photos)
    return f"<h1>{album.name}</h1><div class=grid>{cells}</div>"


def export_window(album):
    choices = "".join(f"<label><input type=radio name=size value={v}>{t}</label>" for v, t in (("original", "Original size"), ("smaller", "Smaller size")))
    return f"<form method=post action=/export/{album.name}>{choices}<button>Export album</button></form>"
