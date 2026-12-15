"""Contour-aware raglan nesting using Shapely polygons."""
from dataclasses import dataclass, asdict
from typing import List, Tuple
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

class NestingError(ValueError): pass

class RaglanNestingEngine:
    """Deterministic bottom-left contour placement; evaluates actual polygon intersections."""
    def __init__(self, sheet_width: float, sheet_height: float, margin: float = 5.0, gap: float = 3.0,
                 step: float = 5.0):
        if min(sheet_width, sheet_height) <= 0: raise NestingError('Ukuran sheet harus positif.')
        if margin < 0 or gap < 0 or step <= 0: raise NestingError('Margin/gap/step tidak valid.')
        self.W, self.H, self.margin, self.gap, self.step = sheet_width, sheet_height, margin, gap, step

    def _poly(self, piece: Piece) -> Polygon:
        if len(piece.points) < 3: raise NestingError(f'{piece.name}: minimal 3 titik kontur.')
        p = Polygon(piece.points)
        if not p.is_valid: p = p.buffer(0)
        if p.is_empty or p.area <= 0: raise NestingError(f'{piece.name}: kontur tidak valid.')
        return p

    def nest(self, pieces: List[Piece]) -> List[Placement]:
        expanded=[]
        for p in pieces:
            if p.quantity < 1: raise NestingError(f'{p.name}: quantity harus >= 1.')
            poly=self._poly(p)
            for i in range(p.quantity): expanded.append((p, poly, i))
        # Large contour first. Sleeve pairs receive adjacent ordering by stable kind/name sorting.
        expanded.sort(key=lambda item: (-item[1].area, item[0].kind, item[0].name, item[2]))
        placed=[]; occupied=[]
        usable=box(self.margin,self.margin,self.W-self.margin,self.H-self.margin)
        if usable.is_empty: raise NestingError('Margin terlalu besar untuk sheet.')
        for piece, original, instance in expanded:
            orientations=[0,180] if piece.allow_180 else [0]
            candidates=[]
            for angle in orientations:
                rotated=rotate(original,angle,origin='centroid')
                minx,miny,maxx,maxy=rotated.bounds
                normalized=translate(rotated,xoff=-minx,yoff=-miny)
                w,h=normalized.bounds[2],normalized.bounds[3]
                if w > usable.bounds[2]-usable.bounds[0] or h > usable.bounds[3]-usable.bounds[1]: continue
                # Bottom-left search grid; candidate positions also include exact edges of existing placements.
                xs=set(self._grid(self.margin,self.W-self.margin-w))
                ys=set(self._grid(self.margin,self.H-self.margin-h))
                for prev in occupied:
                    bx=prev.bounds[2]+self.gap; by=prev.bounds[3]+self.gap
                    if bx <= self.W-self.margin-w: xs.add(round(bx,4))
                    if by <= self.H-self.margin-h: ys.add(round(by,4))
                for y in sorted(ys):
                    for x in sorted(xs):
                        candidate=translate(normalized,xoff=x,yoff=y)
                        if not usable.covers(candidate): continue
                        # gap enforced by expanded collision geometry.
                        collision=candidate.buffer(self.gap/2,join_style=2)
                        if any(collision.intersects(prev.buffer(self.gap/2,join_style=2)) for prev in occupied): continue
                        candidates.append((y,x,angle,candidate))
                    if candidates: break
            if not candidates:
                label=f'{piece.name} #{instance+1}' if piece.quantity>1 else piece.name
                raise NestingError(f'Tidak muat di sheet: {label}. Tambah ukuran sheet atau kurangi gap/margin.')
            y,x,angle,shape=min(candidates,key=lambda c:(c[0],c[1],c[2]))
            occupied.append(shape)
            coords=list(shape.exterior.coords)[:-1]
            placed.append(Placement(piece.name if piece.quantity==1 else f'{piece.name} ({instance+1})',piece.kind,
                                       x,y,shape.bounds[2]-shape.bounds[0],shape.bounds[3]-shape.bounds[1],angle,
                                       [(float(a),float(b)) for a,b in coords]))
        return placed

    def _grid(self, start, end):
        if end < start: return []
        vals=[]; n=int((end-start)/self.step)
        vals=[round(start+i*self.step,4) for i in range(n+1)]
        if not vals or vals[-1] < end: vals.append(round(end,4))
        return vals
