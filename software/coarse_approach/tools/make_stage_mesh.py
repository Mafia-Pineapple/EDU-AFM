"""Turn STL exports of the coarse stage into the small mesh file the app's stage view draws.

  python tools/make_stage_mesh.py <folder with fixed.STL and moving.STL> [cell size in mm]

The two STL files come from the stage assembly in SolidWorks: one of everything that stays still, one
of the carriage and what it carries, both in the assembly's own coordinates (millimetres, Y up). Each
mesh is simplified by snapping its vertices to a grid of the given cell size, which removes detail too
fine to see (threads, knurling, small fillets) and makes the file small enough to ship. The result is
written to coarse_approach/assets/stage.npz.
"""
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "coarse_approach" / "assets" / "stage.npz"


def read_stl(path):
    """Triangles of a binary STL as an (n, 3, 3) array."""
    raw = Path(path).read_bytes()
    count = int(np.frombuffer(raw, dtype="<u4", count=1, offset=80)[0])
    if len(raw) != 84 + 50 * count:
        raise ValueError(f"{path} is not a binary STL")
    record = np.dtype([("normal", "<f4", 3), ("points", "<f4", (3, 3)), ("attribute", "<u2")])
    return np.frombuffer(raw, dtype=record, count=count, offset=84)["points"].astype(np.float64)


def simplify(triangles, cell):
    """Snap vertices to a grid, merge the ones that coincide, and drop triangles that collapse."""
    keys = np.round(triangles.reshape(-1, 3) / cell).astype(np.int64)
    unique, index = np.unique(keys, axis=0, return_inverse=True)
    faces = index.reshape(-1, 3)
    keep = (faces[:, 0] != faces[:, 1]) & (faces[:, 1] != faces[:, 2]) & (faces[:, 0] != faces[:, 2])
    faces = faces[keep]
    faces = faces[np.unique(np.sort(faces, axis=1), axis=0, return_index=True)[1]]     # one of each triangle
    used, faces = np.unique(faces, return_inverse=True)
    return (unique[used] * cell).astype(np.float32), faces.reshape(-1, 3).astype(np.uint32)


def main():
    folder = Path(sys.argv[1])
    cell = float(sys.argv[2]) if len(sys.argv) > 2 else 0.6
    data = {}
    for name in ("fixed", "moving"):
        triangles = read_stl(folder / f"{name}.STL")
        vertices, faces = simplify(triangles, cell)
        low, high = vertices.min(axis=0), vertices.max(axis=0)
        print(f"{name}: {len(triangles):,} triangles -> {len(faces):,}; {len(vertices):,} vertices; "
              f"box {np.round(low, 1)} to {np.round(high, 1)} mm")
        data[f"{name}_vertices"], data[f"{name}_faces"] = vertices, faces
    np.savez_compressed(OUT, **data)
    print(f"wrote {OUT} ({OUT.stat().st_size / 1024:.0f} KB)")


if __name__ == "__main__":
    main()
