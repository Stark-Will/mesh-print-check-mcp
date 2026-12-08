"""Pure-Python STL / OBJ / GLB geometry and 3D-printability inspector."""

from __future__ import annotations

import json
import math
import pathlib
import struct
from collections import defaultdict
from typing import Any, Dict, List, Sequence, Tuple

Vec3 = Tuple[float, float, float]
Tri = Tuple[int, int, int]

MATERIAL_DENSITY_G_CM3 = {
    "pla": 1.24,
    "petg": 1.27,
    "abs": 1.04,
    "tpu": 1.21,
    "resin": 1.15,
}


def _quantize(v: Vec3, eps: float = 1e-5) -> Tuple[int, int, int]:
    return (round(v[0] / eps), round(v[1] / eps), round(v[2] / eps))


def _load_stl(path: pathlib.Path) -> Tuple[List[Vec3], List[Tri]]:
    raw = path.read_bytes()
    # Check binary STL header + exact expected byte length
    if len(raw) >= 84:
        tri_count = struct.unpack("<I", raw[80:84])[0]
        if 84 + tri_count * 50 == len(raw):
            verts: List[Vec3] = []
            vmap: Dict[Tuple[int, int, int], int] = {}
            tris: List[Tri] = []
            offset = 84
            for _ in range(tri_count):
                # 12 bytes normal, 36 bytes 3 vertices, 2 bytes attr
                floats = struct.unpack_from("<12f", raw, offset)
                offset += 50
                idxs = []
                for k in range(3):
                    pt = (floats[3 + k * 3], floats[4 + k * 3], floats[5 + k * 3])
                    key = _quantize(pt)
                    idx = vmap.get(key)
                    if idx is None:
                        idx = len(verts)
                        vmap[key] = idx
                        verts.append(pt)
                    idxs.append(idx)
                tris.append((idxs[0], idxs[1], idxs[2]))
            return verts, tris

    # ASCII STL fallback
    text = raw.decode("utf-8", errors="ignore")
    verts = []
    vmap = {}
    tris = []
    current: List[int] = []
    for line in text.splitlines():
        s = line.strip()
        if s.lower().startswith("vertex "):
            parts = s.split()
            if len(parts) >= 4:
                pt = (float(parts[1]), float(parts[2]), float(parts[3]))
                key = _quantize(pt)
                idx = vmap.get(key)
                if idx is None:
                    idx = len(verts)
                    vmap[key] = idx
                    verts.append(pt)
                current.append(idx)
                if len(current) == 3:
                    tris.append((current[0], current[1], current[2]))
                    current = []
    return verts, tris


def _load_obj(path: pathlib.Path) -> Tuple[List[Vec3], List[Tri]]:
    verts: List[Vec3] = []
    tris: List[Tri] = []
    for line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        s = line.strip()
        if not s or s.startswith("#"):
            continue
        if s.startswith("v "):
            parts = s.split()
            if len(parts) >= 4:
                verts.append((float(parts[1]), float(parts[2]), float(parts[3])))
        elif s.startswith("f "):
            parts = s.split()[1:]
            face_idx: List[int] = []
            for tok in parts:
                raw_idx = tok.split("/")[0]
                if not raw_idx:
                    continue
                i = int(raw_idx)
                face_idx.append(i - 1 if i > 0 else len(verts) + i)
            for k in range(1, len(face_idx) - 1):
                tris.append((face_idx[0], face_idx[k], face_idx[k + 1]))
    return verts, tris


def _load_glb(path: pathlib.Path) -> Tuple[List[Vec3], List[Tri]]:
    raw = path.read_bytes()
    if len(raw) < 20 or raw[:4] != b"glTF":
        raise ValueError("Invalid GLB magic header")
    _version, _length = struct.unpack_from("<II", raw, 4)
    offset = 12
    gltf_json = None
    bin_chunk = b""
    while offset + 8 <= len(raw):
        chunk_len, chunk_type = struct.unpack_from("<II", raw, offset)
        offset += 8
        chunk_data = raw[offset : offset + chunk_len]
        offset += chunk_len
        if chunk_type == 0x4E4F534A:  # JSON
            gltf_json = json.loads(chunk_data.decode("utf-8"))
        elif chunk_type == 0x004E4942:  # BIN
            bin_chunk = chunk_data
    if not gltf_json:
        raise ValueError("GLB missing JSON chunk")

    accessors = gltf_json.get("accessors", [])
    buffer_views = gltf_json.get("bufferViews", [])

    def read_accessor(acc_idx: int) -> List[Any]:
        acc = accessors[acc_idx]
        bv = buffer_views[acc["bufferView"]]
        byte_offset = bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
        count = acc["count"]
        comp_type = acc["componentType"]
        acc_type = acc["type"]
        fmt_map = {5121: "B", 5123: "H", 5125: "I", 5126: "f"}
        size_map = {5121: 1, 5123: 2, 5125: 4, 5126: 4}
        num_map = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}
        fmt = fmt_map[comp_type]
        n = num_map[acc_type]
        stride = bv.get("byteStride") or (size_map[comp_type] * n)
        out = []
        for i in range(count):
            vals = struct.unpack_from(f"<{n}{fmt}", bin_chunk, byte_offset + i * stride)
            out.append(vals[0] if n == 1 else vals)
        return out

    verts: List[Vec3] = []
    tris: List[Tri] = []
    for mesh in gltf_json.get("meshes", []):
        for prim in mesh.get("primitives", []):
            attrs = prim.get("attributes", {})
            if "POSITION" not in attrs:
                continue
            base = len(verts)
            pos = read_accessor(attrs["POSITION"])
            verts.extend((float(p[0]), float(p[1]), float(p[2])) for p in pos)
            if "indices" in prim:
                idxs = read_accessor(prim["indices"])
                for k in range(0, len(idxs) - 2, 3):
                    tris.append((base + idxs[k], base + idxs[k + 1], base + idxs[k + 2]))
            else:
                for k in range(0, len(pos) - 2, 3):
                    tris.append((base + k, base + k + 1, base + k + 2))
    return verts, tris


def load_mesh(file_path: str | pathlib.Path) -> Tuple[List[Vec3], List[Tri], str]:
    p = pathlib.Path(file_path).expanduser().resolve()
    if not p.is_file():
        raise FileNotFoundError(f"Mesh file not found: {p}")
    ext = p.suffix.lower()
    if ext == ".stl":
        v, t = _load_stl(p)
    elif ext == ".obj":
        v, t = _load_obj(p)
    elif ext == ".glb":
        v, t = _load_glb(p)
    else:
        raise ValueError(f"Unsupported format '{ext}'. Supported: .stl, .obj, .glb")
    return v, t, ext.lstrip(".")


def inspect_mesh(
    file_path: str | pathlib.Path,
    bed_mm: Sequence[float] = (256.0, 256.0, 256.0),
) -> Dict[str, Any]:
    verts, tris, fmt = load_mesh(file_path)
    if not verts or not tris:
        return {
            "file": str(file_path),
            "format": fmt,
            "vertices": len(verts),
            "triangles": len(tris),
            "watertight": False,
            "issues": ["Mesh contains no geometry."],
        }

    xs = [v[0] for v in verts]
    ys = [v[1] for v in verts]
    zs = [v[2] for v in verts]
    dims = (max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs))

    edge_counts: Dict[Tuple[int, int], int] = defaultdict(int)
    used_verts = set()
    degenerate = 0
    area_sum = 0.0
    signed_vol6 = 0.0

    for a, b, c in tris:
        if a == b or b == c or a == c:
            degenerate += 1
            continue
        used_verts.update((a, b, c))
        va, vb, vc = verts[a], verts[b], verts[c]
        ab = (vb[0] - va[0], vb[1] - va[1], vb[2] - va[2])
        ac = (vc[0] - va[0], vc[1] - va[1], vc[2] - va[2])
        cx = ab[1] * ac[2] - ab[2] * ac[1]
        cy = ab[2] * ac[0] - ab[0] * ac[2]
        cz = ab[0] * ac[1] - ab[1] * ac[0]
        tri_area = 0.5 * math.sqrt(cx * cx + cy * cy + cz * cz)
        if tri_area < 1e-10:
            degenerate += 1
        area_sum += tri_area
        signed_vol6 += (
            va[0] * (vb[1] * vc[2] - vb[2] * vc[1])
            - va[1] * (vb[0] * vc[2] - vb[2] * vc[0])
            + va[2] * (vb[0] * vc[1] - vb[1] * vc[0])
        )
        for u, w in ((a, b), (b, c), (c, a)):
            key = (u, w) if u < w else (w, u)
            edge_counts[key] += 1

    boundary_edges = sum(1 for cnt in edge_counts.values() if cnt == 1)
    non_manifold_edges = sum(1 for cnt in edge_counts.values() if cnt > 2)
    loose_vertices = max(0, len(verts) - len(used_verts))
    watertight = (boundary_edges == 0 and non_manifold_edges == 0 and len(tris) > 0)
    volume_mm3 = abs(signed_vol6) / 6.0
    volume_cm3 = volume_mm3 / 1000.0
    fits_bed = all(d <= b for d, b in zip(sorted(dims), sorted(bed_mm)))

    issues: List[str] = []
    if boundary_edges > 0:
        issues.append(f"{boundary_edges} open boundary edges (holes) — run Fill Holes / Make Manifold before slicing.")
    if non_manifold_edges > 0:
        issues.append(f"{non_manifold_edges} non-manifold edges (>2 adjacent faces) — clean internal faces in Blender.")
    if degenerate > 0:
        issues.append(f"{degenerate} degenerate zero-area triangles — run Merge by Distance / Degenerate Dissolve.")
    if loose_vertices > 0:
        issues.append(f"{loose_vertices} loose unreferenced vertices.")
    if not fits_bed:
        issues.append(f"Bounding box {tuple(round(d, 2) for d in dims)} exceeds print bed {tuple(bed_mm)} mm.")
    if max(dims) < 1.0:
        issues.append("Max dimension < 1.0 unit — verify whether mesh is exported in meters instead of millimeters.")

    return {
        "file": str(file_path),
        "format": fmt,
        "vertices": len(verts),
        "triangles": len(tris),
        "bounding_box_mm": {
            "x": round(dims[0], 3),
            "y": round(dims[1], 3),
            "z": round(dims[2], 3),
        },
        "fits_print_bed": fits_bed,
        "watertight": watertight,
        "boundary_edges": boundary_edges,
        "non_manifold_edges": non_manifold_edges,
        "degenerate_triangles": degenerate,
        "loose_vertices": loose_vertices,
        "surface_area_mm2": round(area_sum, 3),
        "volume_cm3": round(volume_cm3, 4),
        "issues": issues,
        "print_ready": watertight and fits_bed and max(dims) >= 1.0,
    }


def estimate_filament(
    file_path: str | pathlib.Path,
    material: str = "pla",
    infill_ratio: float = 0.2,
    shell_fraction: float = 0.25,
) -> Dict[str, Any]:
    report = inspect_mesh(file_path)
    mat = material.lower()
    density = MATERIAL_DENSITY_G_CM3.get(mat, 1.24)
    vol_cm3 = float(report.get("volume_cm3", 0.0))
    effective_fill = min(1.0, max(0.05, shell_fraction + (1.0 - shell_fraction) * infill_ratio))
    grams = vol_cm3 * effective_fill * density
    return {
        "file": report["file"],
        "material": mat,
        "density_g_cm3": density,
        "solid_volume_cm3": vol_cm3,
        "effective_fill_ratio": round(effective_fill, 3),
        "estimated_weight_g": round(grams, 2),
        "watertight": report["watertight"],
    }
