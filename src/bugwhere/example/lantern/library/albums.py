"""Albums: an ordered list of photos with a name and a cover."""


class Album:
    def __init__(self, name, photos=()):
        self.name = name
        self.photos = list(photos)
        self.cover = None

    def add(self, photo):
        if photo not in self.photos:
            self.photos.append(photo)

    def pick_cover(self):
        """Wide photos make the best cover."""
        wide = [p for p in self.photos if p.width > p.height]
        self.cover = (wide or self.photos or [None])[0]
        return self.cover

    def sort_by_date(self):
        self.photos.sort(key=lambda p: p.taken)
