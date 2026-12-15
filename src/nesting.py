"""Contour-aware raglan nesting with deterministic bottom-left search."""
from dataclasses import dataclass
from typing import List, Tuple
import math

from shapely.geometry import Polygon, box
from shapely.affinity import rotate, translate


@dataclass
class Piece:
    name: str
    kind: str
    points: List[Tuple[float, float]]
    quantity: int = 1
    allow_180: bool = True


@dataclass
class Placement:
    name: str
    kind: str
    x: float
    y: float
    width: float
    height: float
    rotation: int
    points: List[Tuple[float, float]]


class NestingError(ValueError):
    """Raised when a piece or nesting configuration is invalid."""


class RaglanNestingEngine:
    """Bottom-left contour nesting using buffered polygon collision checks.

    Coordinates are centimetres (cm). Pieces are placed within the sheet's usable
    area, and gap is enforced between contours rather than bounding boxes.
    """

    def __init__(
        self,
        sheet_width: float,
        sheet_height: float,
        margin: float = 5.0,
        gap: float = 3.0,
        step: float = 5.0,
    ):
        values = (sheet_width, sheet_height, margin, gap, step)
        if not all(math.isfinite(float(v)) for v in values):
            raise NestingError("Semua ukuran harus berupa angka finite.")
        if sheet_width <= 0 or sheet_height <= 0:
            raise NestingError("Ukuran sheet harus positif.")
        if margin < 0 or gap < 0 or step <= 0:
            raise NestingError("Margin/gap harus >= 0 dan step harus > 0.")
        if margin * 2 >= sheet_width or margin * 2 >= sheet_height:
            raise NestingError("Margin terlalu besar untuk sheet.")
        self.W = float(sheet_width)
        self.H = float(sheet_height)
        self.margin = float(margin)
        self.gap = float(gap)
        self.step = float(step)

    def _poly(self, piece: Piece) -> Polygon:
        if not piece.name.strip():
            raise NestingError("Nama piece tidak boleh kosong.")
        if len(piece.points) < 3:
            raise NestingError(f"{piece.name}: minimal 3 titik kontur.")
        try:
            coords = [(float(x), float(y)) for x, y in piece.points]
        except (TypeError, ValueError) as exc:
            raise NestingError(f"{piece.name}: koordinat harus berupa pasangan angka.") from exc
        if not all(math.isfinite(x) and math.isfinite(y) for x, y in coords):
            raise NestingError(f"{piece.name}: koordinat mengandung NaN/Infinity.")
        poly = Polygon(coords)
        if not poly.is_valid:
            poly = poly.buffer(0)
        if poly.is_empty or poly.area <= 0 or poly.geom_type != "Polygon":
            raise NestingError(f"{piece.name}: kontur harus berupa satu polygon valid.")
        return poly

    def nest(self, pieces: List[Piece]) -> List[Placement]:
        expanded = []
        for piece in pieces:
            if isinstance(piece.quantity, bool) or not isinstance(piece.quantity, int) or piece.quantity < 1:
                raise NestingError(f"{piece.name}: quantity harus integer >= 1.")
            poly = self._poly(piece)
            for instance in range(piece.quantity):
                expanded.append((piece, poly, instance))

        # Stable ordering: biggest area first, then longest dimension, kind/name.
        expanded.sort(
            key=lambda item: (
                -item[1].area,
                -max(item[1].bounds[2] - item[1].bounds[0], item[1].bounds[3] - item[1].bounds[1]),
                item[0].kind.casefold(),
                item[0].name.casefold(),
                item[2],
            )
        )

        usable = box(self.margin, self.margin, self.W - self.margin, self.H - self.margin)
        placed: List[Placement] = []
        occupied = []

        for piece, original, instance in expanded:
            angles = (0, 180) if piece.allow_180 else (0,)
            best = None

            for angle in angles:
                rotated = rotate(original, angle, origin="centroid")
                minx, miny, maxx, maxy = rotated.bounds
                normalized = translate(rotated, xoff=-minx, yoff=-miny)
                width = maxx - minx
                height = maxy - miny
                max_x = self.W - self.margin - width
                max_y = self.H - self.margin - height
                if max_x < self.margin or max_y < self.margin:
                    continue

                xs = set(self._grid(self.margin, max_x))
                ys = set(self._grid(self.margin, max_y))

                # Add edge-aligned candidates derived from already placed contours.
                for prev in occupied:
                    pb = prev.bounds
                    for candidate_x in (pb[2] + self.gap, pb[0] - self.gap - width):
                        if self.margin <= candidate_x <= max_x:
                            xs.add(round(candidate_x, 4))
                    for candidate_y in (pb[3] + self.gap, pb[1] - self.gap - height):
                        if self.margin <= candidate_y <= max_y:
                            ys.add(round(candidate_y, 4))

                # Scan bottom-to-top, left-to-right; keep the first feasible point
                # for each orientation, then compare orientations by (y, x, angle).
                orientation_best = None
                for y in sorted(ys):
                    for x in sorted(xs):
                        candidate = translate(normalized, xoff=x, yoff=y)
                        if not usable.covers(candidate):
                            continue
                        padded = candidate.buffer(self.gap / 2, join_style=2)
                        if any(padded.intersects(prev.buffer(self.gap / 2, join_style=2)) for prev in occupied):
                            continue
                        orientation_best = (y, x, angle, candidate)
                        break
                    if orientation_best is not None:
                        break

                if orientation_best is not None and (
                    best is None or orientation_best[:3] < best[:3]
                ):
                    best = orientation_best

            if best is None:
                label = f"{piece.name} #{instance + 1}" if piece.quantity > 1 else piece.name
                raise NestingError(
                    f"Tidak muat di sheet: {label}. Tambah ukuran sheet atau kurangi gap/margin."
                )

            y, x, angle, shape = best
            occupied.append(shape)
            coords = list(shape.exterior.coords)[:-1]
            display_name = piece.name if piece.quantity == 1 else f"{piece.name} ({instance + 1})"
            placed.append(
                Placement(
                    display_name,
                    piece.kind,
                    float(x),
                    float(y),
                    float(shape.bounds[2] - shape.bounds[0]),
                    float(shape.bounds[3] - shape.bounds[1]),
                    int(angle),
                    [(float(px), float(py)) for px, py in coords],
                )
            )

        return placed

    def _grid(self, start: float, end: float) -> List[float]:
        if end < start:
            return []
        count = int((end - start) / self.step)
        values = [round(start + i * self.step, 4) for i in range(count + 1)]
        if not values or values[-1] < end:
            values.append(round(end, 4))
        return values
