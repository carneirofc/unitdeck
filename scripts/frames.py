#!/usr/bin/env python3
"""Draw the cards' and the cover's frames in ``src/unitdeck/data/frames`` as brush strokes.

The decks are paintings, and a ruled line looks pasted on beside them. So every line here is a
filled shape whose width and place wander a little, and whose loose ends run thin. The same
numbers give the same frames: run it again after changing a shape, and look at the result.

The cover's frame is drawn at twice its size, and only its corners keep their shape when the window
changes: they end 64 units in.

The three tones of the gradient are those that ``qt/colours.py`` replaces with the deck's metal.
"""

import math
import random
from pathlib import Path

FRAMES = Path(__file__).resolve().parent.parent / "src/unitdeck/data/frames"
WIDTH, HEIGHT = 250, 350
COVER = (960, 480)
Point = tuple[float, float]


def head(width: int, height: int) -> str:
    """The start of a drawing, with the gradient all strokes are filled with."""
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
        f'width="{width}" height="{height}">\n'
        '  <defs><linearGradient id="m" gradientUnits="userSpaceOnUse" x1="0" y1="0" '
        f'x2="{width}" y2="{height}"><stop offset="0" stop-color="#e2c281"/>'
        '<stop offset="0.5" stop-color="#9a7936"/><stop offset="1" stop-color="#d9af59"/>'
        "</linearGradient></defs>\n"
    )


def rounded(
    inset: float, radius: float, *, hollow: bool = False, size: Point = (WIDTH, HEIGHT)
) -> list[Point]:
    """A closed card outline; with ``hollow`` the corners curve inwards."""
    points: list[Point] = []
    right, bottom = size[0] - inset, size[1] - inset
    for x, y, start in (
        (right, inset, -90),
        (right, bottom, 0),
        (inset, bottom, 90),
        (inset, inset, 180),
    ):
        inward = (-1 if x == right else 1, -1 if y == bottom else 1)
        centre = (x, y) if hollow else (x + inward[0] * radius, y + inward[1] * radius)
        for step in range(7):
            turn = step / 6 * 90
            angle = math.radians(start - 90 - turn if hollow else start + turn)
            points.append(
                (centre[0] + radius * math.cos(angle), centre[1] + radius * math.sin(angle))
            )
    return points


def spaced(points: list[Point], step: float, *, closed: bool) -> list[Point]:
    """The same line with its points about ``step`` apart."""
    line = [*points, points[0]] if closed else points
    lengths = [math.dist(a, b) for a, b in zip(line, line[1:], strict=False)]
    count = max(2, round(sum(lengths) / step))
    result, index, passed = [], 0, 0.0
    for number in range(count + (0 if closed else 1)):
        at = sum(lengths) * number / count
        while index < len(lengths) - 1 and passed + lengths[index] < at:
            passed += lengths[index]
            index += 1
        share = (at - passed) / lengths[index] if lengths[index] else 0
        a, b = line[index], line[index + 1]
        result.append((a[0] + (b[0] - a[0]) * share, a[1] + (b[1] - a[1]) * share))
    return result


def smooth(points: list[Point]) -> str:
    """A closed path through the middles of these points, bent at the points."""
    middle = [
        ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        for a, b in zip(points, points[1:] + points[:1], strict=True)
    ]
    curves = "".join(
        f"Q{x:.1f} {y:.1f} {end[0]:.1f} {end[1]:.1f}"
        for (x, y), end in zip(points[1:] + points[:1], middle[1:] + middle[:1], strict=True)
    )
    return f"M{middle[0][0]:.1f} {middle[0][1]:.1f}{curves}Z"


def stroke(
    rng: random.Random, points: list[Point], width: float, *, closed: bool = False, step: float = 9
) -> str:
    """One pull of the brush along these points, as the outline of the paint it leaves."""
    line = spaced(points, step, closed=closed)
    sides: tuple[list[Point], list[Point]] = ([], [])
    for index, (x, y) in enumerate(line):
        before = line[index - 1] if closed or index else line[0]
        after = line[(index + 1) % len(line)] if closed or index < len(line) - 1 else line[-1]
        length = math.dist(before, after) or 1
        normal = ((before[1] - after[1]) / length, (after[0] - before[0]) / length)
        ends = (
            1 if closed else min(1, 0.25 + 1.5 * min(index, len(line) - 1 - index) / len(line) * 2)
        )
        drift = rng.gauss(0, width * 0.14)
        half = width / 2 * ends * min(1.6, max(0.45, rng.gauss(1, 0.2)))
        for side, sign in zip(sides, (1, -1), strict=True):
            side.append(
                (x + normal[0] * (drift + sign * half), y + normal[1] * (drift + sign * half))
            )
    if closed:
        return smooth(sides[0]) + smooth(sides[1][::-1])
    return smooth(sides[0] + sides[1][::-1])


def corners(points: list[Point], size: Point = (WIDTH, HEIGHT)) -> list[list[Point]]:
    """A shape drawn at the top left, in all four corners."""
    return [
        [(size[0] - x if right else x, size[1] - y if low else y) for x, y in points]
        for low in (False, True)
        for right in (False, True)
    ]


def ring(x: float, y: float, radius: float) -> list[Point]:
    """A circle."""
    return [
        (x + radius * math.cos(n / 12 * math.tau), y + radius * math.sin(n / 12 * math.tau))
        for n in range(12)
    ]


def draw(name: str) -> list[str]:
    """The strokes of one frame."""
    rng = random.Random(name)
    if name == "yours":
        return [
            stroke(rng, rounded(7, 8), 2.4, closed=True),
            stroke(rng, rounded(12.5, 4), 1.1, closed=True),
        ]
    if name == "package":
        cut = [(24, 7), (226, 7), (243, 24), (243, 326), (226, 343), (24, 343), (7, 326), (7, 24)]
        return [
            stroke(rng, cut, 2.4, closed=True, step=6),
            *(
                smooth(spaced(each, 3, closed=True))
                for each in corners([(7.5, 7.5), (17, 8), (8, 17)])
            ),
            *(
                stroke(rng, each, 1.3, step=4)
                for each in corners([(12.5, 36), (12.5, 26), (26, 12.5), (36, 12.5)])
            ),
        ]
    if name == "generated":
        return [
            stroke(rng, rounded(7, 19, hollow=True), 2.4, closed=True, step=6),
            *(
                stroke(rng, each, 1.7, closed=True, step=3)
                for each in corners(ring(12.5, 12.5, 4.5))
            ),
            *(smooth(each) for each in corners(ring(12.5, 12.5, 1.5))),
        ]
    if name == "transient":
        bend = [(7, 64), (7, 15), (9.4, 9.4), (15, 7), (64, 7)]
        star = [
            (21, 13),
            (22.6, 19.4),
            (29, 21),
            (22.6, 22.6),
            (21, 29),
            (19.4, 22.6),
            (13, 21),
            (19.4, 19.4),
        ]
        dabs = [[(x, y), (x + 7, y)] for y in (7, 343) for x in range(74, 172, 14)]
        dabs += [[(x, y), (x, y + 7)] for x in (7, 243) for y in range(75, 272, 14)]
        return [
            *(stroke(rng, each, 2.5, step=6) for each in corners(bend)),
            *(stroke(rng, each, 1.9, step=2.4) for each in dabs),
            *("M" + "L".join(f"{x:g} {y:g}" for x, y in each) + "Z" for each in corners(star)[:2]),
        ]
    if name == "cover":
        star = [
            (33, 21),
            (35.5, 30.5),
            (45, 33),
            (35.5, 35.5),
            (33, 45),
            (30.5, 35.5),
            (21, 33),
            (30.5, 30.5),
        ]
        return [
            stroke(rng, rounded(10, 12, size=COVER), 4.6, closed=True, step=16),
            stroke(rng, rounded(23, 38, hollow=True, size=COVER), 2, closed=True, step=14),
            *(smooth(spaced(each, 4, closed=True)) for each in corners(star, COVER)),
        ]
    return [stroke(rng, rounded(7, 8), 1.4, closed=True)]


if __name__ == "__main__":
    for name in ("yours", "package", "generated", "transient", "missing", "cover"):
        paths = "".join(f'<path d="{each}"/>' for each in draw(name))
        start = head(*(COVER if name == "cover" else (WIDTH, HEIGHT)))
        (FRAMES / f"{name}.svg").write_text(
            f'{start}  <g fill="url(#m)" fill-rule="evenodd">{paths}</g>\n</svg>\n'
        )
