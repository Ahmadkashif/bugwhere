"""Find the main colours of a photo, used for search by colour."""


def main_colours(photo, count=5):
    small = photo.convert("RGB").resize((64, 64))
    table = small.quantize(count).getpalette()[: count * 3]
    return [tuple(table[i:i + 3]) for i in range(0, len(table), 3)]


def distance(one, two):
    return sum((a - b) ** 2 for a, b in zip(one, two)) ** 0.5
