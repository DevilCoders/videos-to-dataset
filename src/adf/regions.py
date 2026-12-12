"""Conservative spatial grouping for OCR. Tracks are local to one video stream."""

from __future__ import annotations

import base64
import io
from dataclasses import dataclass
from statistics import median

from PIL import Image

from .models import Observation, digest
from .policy import blockers

# Half-open pixel edges in the OCR input.
Rect = tuple[int, int, int, int]


@dataclass(frozen=True)
class Word:
    text: str
    line: tuple[str, str, str]
    bounds: Rect
    confidence: int


def thumbnail(image: Image.Image) -> str:
    sample = image.copy()
    sample.thumbnail((640, 480))
    buf = io.BytesIO()
    sample.save(buf, "JPEG", quality=87)
    return base64.b64encode(buf.getvalue()).decode()


def populate(item: Observation, words: list[Word], x: int = 0, y: int = 0) -> None:
    lines: dict[tuple[str, str, str], list[str]] = {}
    for word in words:
        lines.setdefault(word.line, []).append(word.text)
        left, t, r, b = word.bounds
        item.boxes.append([left - x, t - y, r - left, b - t, word.confidence])
    item.raw = "\n".join(" ".join(line) for line in lines.values())
    if words:
        item.confidence = round(sum(word.confidence for word in words) / len(words) / 100, 4)


def groups(words: list[Word], size: tuple[int, int], depth: int = 0) -> list[list[Word]]:
    """Recursively cut at empty gutters. Never discard words or reorder within a crop."""
    if len(words) < 2 or depth >= 4:
        return [words]
    height = median(w.bounds[3] - w.bounds[1] for w in words)
    best = 1.0
    cut = None
    for axis, spacing in ((0, 3.0), (1, 1.8)):
        threshold = max(height * spacing, size[axis] * 0.065, 10)
        right = 0
        for word in sorted(words, key=lambda w: w.bounds[axis]):
            start = word.bounds[axis]
            score = (start - right) / threshold
            if right and score > best:
                best = score
                cut = (axis, start)
            right = max(right, word.bounds[axis + 2])
    if cut is None:
        return [words]
    axis, edge = cut
    left = [w for w in words if w.bounds[axis] < edge]
    right_words = [w for w in words if w.bounds[axis] >= edge]
    return groups(left, size, depth + 1) + groups(right_words, size, depth + 1)


def bounds(words: list[Word], size: tuple[int, int]) -> Rect:
    pad = max(4, round(median(w.bounds[3] - w.bounds[1] for w in words) * 0.45))
    return (
        max(0, min(w.bounds[0] for w in words) - pad),
        max(0, min(w.bounds[1] for w in words) - pad),
        min(size[0], max(w.bounds[2] for w in words) + pad),
        min(size[1], max(w.bounds[3] for w in words) + pad),
    )


def overlap(a: Rect, b: Rect) -> float:
    area = max(0, min(a[2], b[2]) - max(a[0], b[0])) * max(0, min(a[3], b[3]) - max(a[1], b[1]))
    union = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - area
    return area / union if union else 0


@dataclass
class Track:
    bounds: Rect
    number: int
    signature: str
    repeats: int


class RegionTracker:
    """One-to-one geometry matching between adjacent observations. No inferred text."""

    def __init__(self) -> None:
        self.previous: list[Track] = []
        self.size = (0, 0)
        self.serial = 0

    def assign(self, rect: Rect, text: str) -> Track:
        ranked = sorted(
            ((overlap(rect, t.bounds), t.number, t) for t in self.previous), reverse=True
        )
        signature = digest(text)
        if (
            ranked
            and ranked[0][0] >= 0.45
            and (len(ranked) == 1 or ranked[0][0] - ranked[1][0] > 0.15)
        ):
            old = ranked[0][2]
            self.previous.remove(old)
            return Track(
                rect, old.number, signature, old.repeats + 1 if signature == old.signature else 1
            )
        self.serial += 1
        return Track(rect, self.serial, signature, 1)

    def split(
        self, image: Image.Image, original: tuple[int, int], item: Observation, words: list[Word]
    ) -> list[Observation]:
        if not words or blockers(item.raw):
            # A sensitive phrase can span more than one proposed region. Never release fragments.
            self.previous = []
            return [item]
        if self.size != original:
            self.previous = []
            self.size = original
        observations = []
        active = []
        width, height = image.size
        parts = groups(words, image.size)
        for part in parts:
            rect = bounds(part, image.size)
            left, t, r, b = rect
            if len(parts) == 1:
                result = item
                crop = (0, 0, width, height)
            else:
                result = Observation(
                    "",
                    dict(item.where),
                    item.kind,
                    item.method,
                    preview=thumbnail(image.crop(rect)),
                    issues=list(item.issues),
                )
                populate(result, part, left, t)
                result.where["pixels"] = [r - left, b - t]
                crop = rect
            track = self.assign(rect, result.raw)
            active.append(track)
            # Map half-open crop edges outward so no contributing source pixels are lost.
            x, y, x2, y2 = crop
            ow, oh = original
            result.where.update(
                track=track.number,
                frame_pixels=list(original),
                crop=[
                    x * ow // width,
                    y * oh // height,
                    (x2 * ow + width - 1) // width,
                    (y2 * oh + height - 1) // height,
                ],
                repeat_count=track.repeats,
            )
            if track.repeats >= 3 and (b <= height * 0.2 or t >= height * 0.8):
                result.issues.append("persistent-margin")
            observations.append(result)
        self.previous = active
        return observations
