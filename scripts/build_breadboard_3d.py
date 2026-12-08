"""Procedural Blender 5.2 generator for CPE 223 Experiment 1 (IC 7493) 3D breadboard models.

Generates all five Mod-N counter builds on an accurate 830-tie-point MB-102 breadboard
(2.54 mm real-world pitch, 1 Blender unit = 1 meter), with semantic object naming for
step-by-step assembly toggling and live 3D LED animation in Three.js.

Run headless:
    blender --background --factory-startup --python scripts/build_breadboard_3d.py
"""
from __future__ import annotations

import json
import math
import os
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

# ---------------------------------------------------------------------------
# Paths & Constants (meters, real-world MB-102 scale)
# ---------------------------------------------------------------------------
PROJECT_ROOT = Path(__file__).resolve().parent.parent
ASSETS_DIR = PROJECT_ROOT / "assets"
BLEND_DIR = PROJECT_ROOT / "blend"
TEX_DIR = PROJECT_ROOT / "blend" / "textures"

PITCH = 0.00254          # 2.54 mm breadboard grid pitch
COLS = 63
BB_LEN_X = 0.1651        # 165.1 mm (65 pitches)
BB_WID_Y = 0.0550        # 55.0 mm
BB_HGT_Z = 0.0095        # 9.5 mm thick ABS body
Z_TOP = BB_HGT_Z
TRENCH_HALF_W = 0.0019   # 3.8 mm center DIP trench width
TRENCH_DEPTH = 0.0014

# Standard 830-tie-point MB-102 power rail groups (10 groups of 5 = 50 holes/rail)
RAIL_GROUPS = [
    range(2, 7), range(8, 13), range(14, 19), range(20, 25), range(26, 31),
    range(33, 38), range(39, 44), range(45, 50), range(51, 56), range(57, 62),
]
RAIL_COLS = sorted({c for g in RAIL_GROUPS for c in g})

ROW_Y = {
    "bot_minus": -8.8 * PITCH,
    "bot_plus":  -7.8 * PITCH,
    "a": -5.5 * PITCH,
    "b": -4.5 * PITCH,
    "c": -3.5 * PITCH,
    "d": -2.5 * PITCH,
    "e": -1.5 * PITCH,
    "f":  1.5 * PITCH,
    "g":  2.5 * PITCH,
    "h":  3.5 * PITCH,
    "i":  4.5 * PITCH,
    "j":  5.5 * PITCH,
    "top_minus":  7.8 * PITCH,
    "top_plus":   8.8 * PITCH,
}


def hole_xy(col: int, row: str) -> tuple[float, float]:
    """Return exact (x, y) in meters for a valid MB-102 breadboard hole."""
    if row not in ROW_Y:
        raise ValueError(f"Unknown row: {row}")
    if row in ("bot_minus", "bot_plus", "top_minus", "top_plus"):
        if col not in RAIL_COLS:
            raise ValueError(f"Column {col} is not a valid MB-102 power rail hole")
    else:
        if not (1 <= col <= COLS):
            raise ValueError(f"Column {col} out of range 1..{COLS}")
    x = (col - 32.0) * PITCH
    return x, ROW_Y[row]


# ---------------------------------------------------------------------------
# Crisp 5x7 Bitmap Font for Breadboard Silkscreen & IC Markings
# ---------------------------------------------------------------------------
FONT_5X7 = {
    "0": ["01110", "10001", "10011", "10101", "11001", "10001", "01110"],
    "1": ["00100", "01100", "00100", "00100", "00100", "00100", "01110"],
    "2": ["01110", "10001", "00001", "00110", "01000", "10000", "11111"],
    "3": ["11110", "00001", "00001", "01110", "00001", "00001", "11110"],
    "4": ["00010", "00110", "01010", "10010", "11111", "00010", "00010"],
    "5": ["11111", "10000", "11110", "00001", "00001", "10001", "01110"],
    "6": ["01110", "10000", "11110", "10001", "10001", "10001", "01110"],
    "7": ["11111", "00001", "00010", "00100", "01000", "01000", "01000"],
    "8": ["01110", "10001", "10001", "01110", "10001", "10001", "01110"],
    "9": ["01110", "10001", "10001", "01111", "00001", "00010", "01100"],
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "B": ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
    "C": ["01110", "10001", "10000", "10000", "10000", "10001", "01110"],
    "D": ["11100", "10010", "10001", "10001", "10001", "10010", "11100"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "F": ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    "G": ["01110", "10001", "10000", "10111", "10001", "10001", "01110"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "I": ["01110", "00100", "00100", "00100", "00100", "00100", "01110"],
    "J": ["00111", "00010", "00010", "00010", "10010", "10010", "01100"],
    "L": ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    "M": ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    "P": ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    "Q": ["01110", "10001", "10001", "10001", "10101", "10010", "01101"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "U": ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    "V": ["10001", "10001", "10001", "10001", "10001", "01010", "00100"],
    "W": ["10001", "10001", "10001", "10101", "10101", "11011", "10001"],
    "X": ["10001", "10001", "01010", "00100", "01010", "10001", "10001"],
    "a": ["00000", "00000", "01110", "00001", "01111", "10001", "01111"],
    "b": ["10000", "10000", "11110", "10001", "10001", "10001", "11110"],
    "c": ["00000", "00000", "01110", "10000", "10000", "10001", "01110"],
    "d": ["00001", "00001", "01111", "10001", "10001", "10001", "01111"],
    "e": ["00000", "00000", "01110", "10001", "11111", "10000", "01110"],
    "f": ["00110", "01001", "01000", "11100", "01000", "01000", "01000"],
    "g": ["00000", "01111", "10001", "10001", "01111", "00001", "01110"],
    "h": ["10000", "10000", "11110", "10001", "10001", "10001", "10001"],
    "i": ["00100", "00000", "01100", "00100", "00100", "00100", "01110"],
    "j": ["00010", "00000", "00110", "00010", "00010", "10010", "01100"],
    "+": ["00000", "00100", "00100", "11111", "00100", "00100", "00000"],
    "-": ["00000", "00000", "00000", "11111", "00000", "00000", "00000"],
    " ": ["00000", "00000", "00000", "00000", "00000", "00000", "00000"],
}


def draw_text(img: np.ndarray, text: str, cx: int, cy: int, scale: int, color: tuple[float, float, float]) -> None:
    """Draw centered crisp bitmap text into an (H, W, 4) float32 image (y=0 at bottom)."""
    h, w, _ = img.shape
    char_w = 6 * scale
    total_w = len(text) * char_w - scale
    total_h = 7 * scale
    x0 = int(round(cx - total_w / 2))
    y_top = int(round(cy + total_h / 2))
    for ci, ch in enumerate(text):
        glyph = FONT_5X7.get(ch, FONT_5X7[" "])
        gx = x0 + ci * char_w
        for row_idx, row_str in enumerate(glyph):
            for col_idx, bit in enumerate(row_str):
                if bit == "1":
                    px0 = max(0, gx + col_idx * scale)
                    px1 = min(w, gx + (col_idx + 1) * scale)
                    py1 = min(h, y_top - row_idx * scale)
                    py0 = max(0, y_top - (row_idx + 1) * scale)
                    if px1 > px0 and py1 > py0:
                        img[py0:py1, px0:px1, 0:3] = color


def make_packed_image(name: str, rgba: np.ndarray) -> bpy.types.Image:
    """Create a Blender sRGB image from (H, W, 4) float32 [0..1] array and pack it."""
    h, w, _ = rgba.shape
    img = bpy.data.images.new(name, width=w, height=h, alpha=True)
    img.colorspace_settings.name = "sRGB"
    img.pixels.foreach_set(rgba.ravel())
    TEX_DIR.mkdir(parents=True, exist_ok=True)
    out_png = TEX_DIR / f"{name}.png"
    img.filepath_raw = str(out_png)
    img.file_format = "PNG"
    img.save()
    img.pack()
    return img


def generate_breadboard_top_texture() -> bpy.types.Image:
    """Generate crisp 2560x852 MB-102 top-deck texture with 830 shaded holes, rails & labels."""
    W, H = 2560, 852
    img = np.ones((H, W, 4), dtype=np.float32)
    # Warm off-white ABS plastic base
    img[:, :, 0] = 0.915
    img[:, :, 1] = 0.908
    img[:, :, 2] = 0.885
    img[:, :, 3] = 1.0

    def xy_to_px(x: float, y: float) -> tuple[int, int]:
        u = (x + BB_LEN_X / 2.0) / BB_LEN_X
        v = (y + BB_WID_Y / 2.0) / BB_WID_Y
        return int(round(u * (W - 1))), int(round(v * (H - 1)))

    # Subtle power-rail channel seam lines
    for seam_y in (-6.65 * PITCH, 6.65 * PITCH):
        _, py = xy_to_px(0.0, seam_y)
        img[max(0, py - 2):min(H, py + 2), :, 0:3] = (0.78, 0.77, 0.75)

    # Center DIP trench subtle tint
    _, t0 = xy_to_px(0.0, -TRENCH_HALF_W)
    _, t1 = xy_to_px(0.0, TRENCH_HALF_W)
    img[t0:t1, :, 0:3] = (0.84, 0.835, 0.815)

    # Red (+) and Blue (-) power rail stripes
    red_c = (0.82, 0.14, 0.14)
    blue_c = (0.11, 0.34, 0.78)
    x_l, _ = xy_to_px((2 - 32) * PITCH - 0.002, 0)
    x_r, _ = xy_to_px((61 - 32) * PITCH + 0.002, 0)

    def draw_stripe(y_m: float, color: tuple[float, float, float]) -> None:
        _, py = xy_to_px(0.0, y_m)
        img[max(0, py - 4):min(H, py + 4), x_l:x_r, 0:3] = color

    draw_stripe(ROW_Y["top_plus"] + 0.65 * PITCH, red_c)
    draw_stripe(ROW_Y["top_minus"] - 0.62 * PITCH, blue_c)
    draw_stripe(ROW_Y["bot_plus"] + 0.62 * PITCH, red_c)
    draw_stripe(ROW_Y["bot_minus"] - 0.65 * PITCH, blue_c)

    # Polarity + / - signs at both ends
    for end_x in (-BB_LEN_X / 2.0 + 0.0042, BB_LEN_X / 2.0 - 0.0042):
        px, py = xy_to_px(end_x, ROW_Y["top_plus"])
        draw_text(img, "+", px, py, 3, red_c)
        px, py = xy_to_px(end_x, ROW_Y["top_minus"])
        draw_text(img, "-", px, py, 3, blue_c)
        px, py = xy_to_px(end_x, ROW_Y["bot_plus"])
        draw_text(img, "+", px, py, 3, red_c)
        px, py = xy_to_px(end_x, ROW_Y["bot_minus"])
        draw_text(img, "-", px, py, 3, blue_c)

    # Draw all 830 crisp bevelled square socket holes with subtle inner contact sheen
    def draw_hole(x_m: float, y_m: float) -> None:
        cx, cy = xy_to_px(x_m, y_m)
        r_outer = 11  # chamfered bezel (~1.4 mm)
        r_inner = 7   # dark recessed socket (~0.9 mm)
        # Bevel highlight bottom-right, shadow top-left
        img[cy - r_outer:cy + r_outer + 1, cx - r_outer:cx + r_outer + 1, 0:3] = (0.76, 0.75, 0.73)
        img[cy + r_inner:cy + r_outer + 1, cx - r_outer:cx + r_outer + 1, 0:3] = (0.64, 0.63, 0.61)
        img[cy - r_outer:cy - r_inner, cx - r_outer:cx + r_outer + 1, 0:3] = (0.95, 0.95, 0.94)
        # Dark interior pocket
        img[cy - r_inner:cy + r_inner + 1, cx - r_inner:cx + r_inner + 1, 0:3] = (0.07, 0.075, 0.085)
        # Subtle metallic spring clip glint inside socket
        img[cy - 2:cy + 3, cx - 5:cx - 2, 0:3] = (0.28, 0.30, 0.33)
        img[cy - 2:cy + 3, cx + 3:cx + 6, 0:3] = (0.28, 0.30, 0.33)

    for col in range(1, COLS + 1):
        for r in ("a", "b", "c", "d", "e", "f", "g", "h", "i", "j"):
            draw_hole(*hole_xy(col, r))
    for col in RAIL_COLS:
        for r in ("bot_minus", "bot_plus", "top_minus", "top_plus"):
            draw_hole(*hole_xy(col, r))

    # Printed column numbers (1, 5, 10, ..., 60) on top and bottom margins
    ink = (0.22, 0.24, 0.28)
    for col in [1, 5, 10, 15, 20, 25, 30, 35, 40, 45, 50, 55, 60]:
        x_m = (col - 32.0) * PITCH
        px, py_top = xy_to_px(x_m, 6.28 * PITCH)
        draw_text(img, str(col), px, py_top, 2, ink)
        px, py_bot = xy_to_px(x_m, -6.28 * PITCH)
        draw_text(img, str(col), px, py_bot, 2, ink)

    # Printed row letters (a..j) at left and right ends
    for r in ("a", "b", "c", "d", "e", "f", "g", "h", "i", "j"):
        for end_x in (-BB_LEN_X / 2.0 + 0.0022, BB_LEN_X / 2.0 - 0.0022):
            px, py = xy_to_px(end_x, ROW_Y[r])
            draw_text(img, r, px, py, 2, ink)

    return make_packed_image("MB102_TopSilkscreen", img)


def generate_chip_top_texture(name: str, line1: str, line2: str = "") -> bpy.types.Image:
    """Generate dark epoxy IC top texture with white laser-etched marking & pin-1 dot."""
    W, H = 512, 256
    img = np.ones((H, W, 4), dtype=np.float32)
    img[:, :, 0:3] = (0.11, 0.115, 0.125)
    img[:, :, 3] = 1.0
    # Subtle matte border
    img[0:10, :, 0:3] = (0.15, 0.155, 0.165)
    img[-10:, :, 0:3] = (0.15, 0.155, 0.165)
    # Pin-1 dot on bottom-left (since DIP pin 1 is bottom-left in top view)
    yy, xx = np.ogrid[:H, :W]
    dot = (xx - 58) ** 2 + (yy - 56) ** 2 <= 18 ** 2
    img[dot, 0:3] = (0.62, 0.64, 0.68)
    # Notch arc indicator at far left center
    notch = (xx - 0) ** 2 + (yy - H // 2) ** 2 <= 32 ** 2
    img[notch, 0:3] = (0.055, 0.058, 0.065)
    # Laser-etched silkscreen text
    silk = (0.86, 0.88, 0.91)
    if line2:
        draw_text(img, line1, W // 2 + 14, int(H * 0.64), 6, silk)
        draw_text(img, line2, W // 2 + 14, int(H * 0.34), 4, (0.68, 0.70, 0.75))
    else:
        draw_text(img, line1, W // 2 + 14, H // 2, 7, silk)
    return make_packed_image(name, img)


# ---------------------------------------------------------------------------
# Material Factory (Blender 5.2+ Principled BSDF, zero deprecated calls)
# ---------------------------------------------------------------------------
MAT_CACHE: dict[str, bpy.types.Material] = {}


def get_principled(mat: bpy.types.Material) -> bpy.types.Node:
    for n in mat.node_tree.nodes:
        if n.type == "BSDF_PRINCIPLED":
            return n
    raise RuntimeError(f"No Principled BSDF in {mat.name}")


def srgb_to_linear(rgb: tuple[float, float, float]) -> tuple[float, float, float]:
    """Convert standard sRGB [0..1] color to Blender/glTF linear RGB."""
    out = []
    for c in rgb:
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return (out[0], out[1], out[2])


def make_material(
    name: str,
    color: tuple[float, float, float],
    roughness: float = 0.45,
    metallic: float = 0.0,
    emission: tuple[float, float, float] | None = None,
    emission_strength: float = 0.0,
    transmission: float = 0.0,
    coat: float = 0.0,
    image: bpy.types.Image | None = None,
    unique: bool = False,
) -> bpy.types.Material:
    if not unique and name in MAT_CACHE:
        return MAT_CACHE[name]
    mat = bpy.data.materials.new(name=name)
    bsdf = get_principled(mat)
    lin_col = color if image is not None else srgb_to_linear(color)
    bsdf.inputs["Base Color"].default_value = (*lin_col, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if coat > 0.0 and "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
    if transmission > 0.0 and "Transmission Weight" in bsdf.inputs:
        bsdf.inputs["Transmission Weight"].default_value = transmission
    if emission is not None and emission_strength > 0.0:
        bsdf.inputs["Emission Color"].default_value = (*srgb_to_linear(emission), 1.0)
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    if image is not None:
        nt = mat.node_tree
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = image
        tex.location = (-340, 260)
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    if not unique:
        MAT_CACHE[name] = mat
    return mat


# ---------------------------------------------------------------------------
# Watertight BMesh Helpers (Auto UVs, Outward Normals, Scale=1)
# ---------------------------------------------------------------------------
def apply_box_uv(bm: bmesh.types.BMesh, scale: float = 20.0) -> None:
    """Assign clean box-projected UVs to every loop so zero meshes lack UVs."""
    uv_layer = bm.loops.layers.uv.verify()
    for f in bm.faces:
        n = f.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for lp in f.loops:
            co = lp.vert.co
            if az >= ax and az >= ay:
                lp[uv_layer].uv = (co.x * scale, co.y * scale)
            elif ax >= ay:
                lp[uv_layer].uv = (co.y * scale, co.z * scale)
            else:
                lp[uv_layer].uv = (co.x * scale, co.z * scale)


def finish_mesh_object(
    name: str,
    bm: bmesh.types.BMesh,
    materials: list[bpy.types.Material],
    collection: bpy.types.Collection,
    auto_uv: bool = True,
    smooth: bool = False,
) -> bpy.types.Object:
    """Finalize bmesh into a clean scene object with outward normals and UVs."""
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-6)
    bm.normal_update()
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    if auto_uv:
        apply_box_uv(bm)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for m in materials:
        me.materials.append(m)
    if smooth:
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    ob = bpy.data.objects.new(name, me)
    collection.objects.link(ob)
    return ob


def add_box(
    bm: bmesh.types.BMesh,
    center: Vector,
    size: Vector,
    mat_idx: int = 0,
    bevel: float = 0.0,
) -> list[bmesh.types.BMFace]:
    ret = bmesh.ops.create_cube(bm, size=1.0)
    verts = ret["verts"]
    scale_m = Matrix.Diagonal((size.x, size.y, size.z, 1.0))
    trans_m = Matrix.Translation(center)
    bmesh.ops.transform(bm, matrix=trans_m @ scale_m, verts=verts)
    faces = list({f for v in verts for f in v.link_faces})
    for f in faces:
        f.material_index = mat_idx
    if bevel > 0.0:
        edges = list({e for v in verts for e in v.link_edges})
        bmesh.ops.bevel(bm, geom=edges, offset=bevel, segments=2, affect="EDGES", clamp_overlap=True)
        faces = list({f for v in bm.verts for f in v.link_faces if f.material_index == mat_idx})
    return faces


def add_cylinder(
    bm: bmesh.types.BMesh,
    p0: Vector,
    p1: Vector,
    radius: float,
    segments: int = 12,
    mat_idx: int = 0,
) -> None:
    vec = p1 - p0
    length = vec.length
    if length < 1e-6:
        return
    mid = (p0 + p1) * 0.5
    z_axis = Vector((0.0, 0.0, 1.0))
    rot = z_axis.rotation_difference(vec.normalized()).to_matrix().to_4x4()
    ret = bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=True,
        segments=segments,
        radius1=radius,
        radius2=radius,
        depth=length,
    )
    verts = ret["verts"]
    bmesh.ops.transform(bm, matrix=Matrix.Translation(mid) @ rot, verts=verts)
    for f in {f for v in verts for f in v.link_faces}:
        f.material_index = mat_idx


def add_lathe_along_axis(
    bm: bmesh.types.BMesh,
    origin: Vector,
    axis: Vector,
    profile: list[tuple[float, float]],
    seg_mats: list[int],
    segments: int = 16,
    cap_start_mat: int | None = None,
    cap_end_mat: int | None = None,
    sector_mat_fn=None,
) -> None:
    """Build a single continuous closed manifold surface of revolution along `axis`.

    `profile` is a list of (t_along_axis, radius) pairs (len N >= 2).
    `seg_mats` has length N - 1 specifying material index for each ring band.
    """
    a = axis.normalized()
    ref = Vector((1.0, 0.0, 0.0)) if abs(a.x) < 0.85 else Vector((0.0, 1.0, 0.0))
    u = (ref - a * ref.dot(a)).normalized()
    v = a.cross(u).normalized()

    rings: list[list[bmesh.types.BMVert]] = []
    for t_val, rad in profile:
        if rad <= 1e-7:
            rings.append([bm.verts.new(origin + a * t_val)])
        else:
            ring = []
            for s in range(segments):
                ang = 2.0 * math.pi * s / segments
                pos = origin + a * t_val + (u * math.cos(ang) + v * math.sin(ang)) * rad
                ring.append(bm.verts.new(pos))
            rings.append(ring)

    # Connect successive rings
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        m_default = seg_mats[i]
        if len(r0) == 1 and len(r1) > 1:
            c = r0[0]
            for s in range(segments):
                sn = (s + 1) % segments
                f = bm.faces.new((c, r1[sn], r1[s]))
                f.material_index = m_default
        elif len(r0) > 1 and len(r1) == 1:
            c = r1[0]
            for s in range(segments):
                sn = (s + 1) % segments
                f = bm.faces.new((r0[s], r0[sn], c))
                f.material_index = m_default
        elif len(r0) > 1 and len(r1) > 1:
            for s in range(segments):
                sn = (s + 1) % segments
                f = bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))
                if sector_mat_fn is not None:
                    ang_mid = 2.0 * math.pi * (s + 0.5) / segments
                    radial = (u * math.cos(ang_mid) + v * math.sin(ang_mid)).normalized()
                    f.material_index = sector_mat_fn(i, radial, m_default)
                else:
                    f.material_index = m_default

    # Optional triangle-fan caps for open ends with radius > 0
    if cap_start_mat is not None and len(rings[0]) > 1:
        c0 = bm.verts.new(origin + a * profile[0][0])
        for s in range(segments):
            sn = (s + 1) % segments
            f = bm.faces.new((c0, rings[0][sn], rings[0][s]))
            f.material_index = cap_start_mat
    if cap_end_mat is not None and len(rings[-1]) > 1:
        c1 = bm.verts.new(origin + a * profile[-1][0])
        for s in range(segments):
            sn = (s + 1) % segments
            f = bm.faces.new((c1, rings[-1][s], rings[-1][sn]))
            f.material_index = cap_end_mat


def add_bent_strip(
    bm: bmesh.types.BMesh,
    pts: list[Vector],
    widths: list[float],
    thickness: float,
    side_axis: Vector,
    mat_idx: int = 0,
) -> None:
    """Build a single watertight continuous rectangular metallic leg strip along 3D pts."""
    sa = side_axis.normalized()
    rings: list[list[bmesh.types.BMVert]] = []
    for i, p in enumerate(pts):
        if i == 0:
            t = (pts[1] - pts[0]).normalized()
        elif i == len(pts) - 1:
            t = (pts[-1] - pts[-2]).normalized()
        else:
            t1 = (pts[i] - pts[i - 1]).normalized()
            t2 = (pts[i + 1] - pts[i]).normalized()
            t = (t1 + t2)
            t = t.normalized() if t.length > 1e-6 else t1
        n = sa.cross(t).normalized()
        hw = widths[i] * 0.5
        ht = thickness * 0.5
        ring = [
            bm.verts.new(p - sa * hw - n * ht),
            bm.verts.new(p + sa * hw - n * ht),
            bm.verts.new(p + sa * hw + n * ht),
            bm.verts.new(p - sa * hw + n * ht),
        ]
        rings.append(ring)

    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for s in range(4):
            sn = (s + 1) % 4
            f = bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))
            f.material_index = mat_idx

    f0 = bm.faces.new((rings[0][3], rings[0][2], rings[0][1], rings[0][0]))
    f0.material_index = mat_idx
    f1 = bm.faces.new((rings[-1][0], rings[-1][1], rings[-1][2], rings[-1][3]))
    f1.material_index = mat_idx


def add_tube_along_points(
    bm: bmesh.types.BMesh,
    pts: list[Vector],
    radius: float,
    sides: int = 10,
    mat_idx: int = 0,
) -> None:
    """Build a closed watertight swept tube along a 3D polyline using parallel transport."""
    if len(pts) < 2:
        return
    rings: list[list[bmesh.types.BMVert]] = []
    tangents: list[Vector] = []
    for i in range(len(pts)):
        if i == 0:
            t = (pts[1] - pts[0]).normalized()
        elif i == len(pts) - 1:
            t = (pts[-1] - pts[-2]).normalized()
        else:
            t = (pts[i + 1] - pts[i - 1]).normalized()
        tangents.append(t)

    # Initial frame
    t0 = tangents[0]
    ref = Vector((1.0, 0.0, 0.0)) if abs(t0.x) < 0.85 else Vector((0.0, 1.0, 0.0))
    n = (ref - t0 * ref.dot(t0)).normalized()
    b = t0.cross(n).normalized()

    for i, p in enumerate(pts):
        if i > 0:
            rot = tangents[i - 1].rotation_difference(tangents[i])
            n = (rot @ n).normalized()
            b = tangents[i].cross(n).normalized()
        ring = []
        for s in range(sides):
            ang = 2.0 * math.pi * s / sides
            pos = p + (n * math.cos(ang) + b * math.sin(ang)) * radius
            ring.append(bm.verts.new(pos))
        rings.append(ring)

    # Side quads
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for s in range(sides):
            sn = (s + 1) % sides
            f = bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))
            f.material_index = mat_idx

    # End caps (fan to center vert so no n-gons or degenerate faces)
    c0 = bm.verts.new(pts[0])
    c1 = bm.verts.new(pts[-1])
    for s in range(sides):
        sn = (s + 1) % sides
        f0 = bm.faces.new((c0, rings[0][sn], rings[0][s]))
        f0.material_index = mat_idx
        f1 = bm.faces.new((c1, rings[-1][s], rings[-1][sn]))
        f1.material_index = mat_idx


# ---------------------------------------------------------------------------
# Component Builders
# ---------------------------------------------------------------------------
def build_breadboard(col_root: bpy.types.Collection, top_tex: bpy.types.Image) -> None:
    """Build the 830-tie-point MB-102 breadboard with recessed center trench & UV deck."""
    mat_abs = make_material("Mat_BB_ABS", (0.90, 0.895, 0.875), roughness=0.38)
    mat_top = make_material("Mat_BB_TopDeck", (1.0, 1.0, 1.0), roughness=0.40, image=top_tex)
    mat_base = make_material("Mat_BB_SteelBack", (0.72, 0.74, 0.77), roughness=0.35, metallic=0.85)

    # Main molded ABS body as a single watertight profiled prism extruded along X,
    # with the center DIP trench recessed cleanly into the top face!
    bm = bmesh.new()
    hx = BB_LEN_X * 0.5
    hy = BB_WID_Y * 0.5
    z_bot = 0.0012  # sits cleanly on 1.2 mm steel backing plate (> 1.0 mm from Z=0)
    z_trench = Z_TOP - TRENCH_DEPTH
    tw = TRENCH_HALF_W
    tw_bot = TRENCH_HALF_W - 0.00035

    # Cross-section in YZ plane (CCW when viewed from +X)
    profile_yz = [
        (-hy, z_bot),
        (hy, z_bot),
        (hy, Z_TOP),
        (tw, Z_TOP),
        (tw_bot, z_trench),
        (-tw_bot, z_trench),
        (-tw, Z_TOP),
        (-hy, Z_TOP),
    ]
    left_v = [bm.verts.new((-hx, y, z)) for (y, z) in profile_yz]
    right_v = [bm.verts.new((hx, y, z)) for (y, z) in profile_yz]

    # Extrude sides
    n_p = len(profile_yz)
    for i in range(n_p):
        j = (i + 1) % n_p
        f = bm.faces.new((left_v[i], right_v[i], right_v[j], left_v[j]))
        # Top flat decks (indices 2->3 and 6->7) get the silkscreen UV material
        if i in (2, 6):
            f.material_index = 1
        else:
            f.material_index = 0

    # End caps (triangulated cleanly into quads/tris so zero n-gons!)
    # Split profile cleanly along vertical lines at -tw and +tw
    f_left = bm.faces.new(list(reversed(left_v)))
    f_left.material_index = 0
    f_right = bm.faces.new(right_v)
    f_right.material_index = 0
    bmesh.ops.triangulate(bm, faces=[f_left, f_right])

    # Small outer chamfer on top outer edges only? Keep crisp & clean UV planar mapping!
    bm.normal_update()
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])

    # Planar UV mapping for top deck faces (exact 1:1 with BB_LEN_X x BB_WID_Y!)
    uv_layer = bm.loops.layers.uv.verify()
    for f in bm.faces:
        if f.material_index == 1:
            for lp in f.loops:
                u = (lp.vert.co.x + hx) / BB_LEN_X
                v = (lp.vert.co.y + hy) / BB_WID_Y
                lp[uv_layer].uv = (u, v)
        else:
            n = f.normal
            ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
            for lp in f.loops:
                co = lp.vert.co
                if az >= ax and az >= ay:
                    lp[uv_layer].uv = (co.x * 10.0, co.y * 10.0)
                elif ax >= ay:
                    lp[uv_layer].uv = (co.y * 10.0, co.z * 10.0)
                else:
                    lp[uv_layer].uv = (co.x * 10.0, co.z * 10.0)

    finish_mesh_object("Step0_Breadboard_Body", bm, [mat_abs, mat_top], col_root, auto_uv=False)

    # Bottom metallic adhesive backing plate (0.0 to 1.2 mm, flush with body bottom at z_bot=1.2 mm)
    bm_plate = bmesh.new()
    add_box(bm_plate, Vector((0.0, 0.0, 0.0006)), Vector((BB_LEN_X - 0.002, BB_WID_Y - 0.002, 0.0012)), mat_idx=0)
    finish_mesh_object("Step0_Breadboard_Backplate", bm_plate, [mat_base], col_root)


def build_dip_ic(
    name: str,
    start_col: int,
    pin_count: int,
    label1: str,
    label2: str,
    collection: bpy.types.Collection,
) -> None:
    """Build a realistic DIP-8 or DIP-14 IC straddling rows e and f with laser-etched top."""
    half = pin_count // 2
    x_left, _ = hole_xy(start_col, "e")
    x_right, _ = hole_xy(start_col + half - 1, "e")
    cx = 0.5 * (x_left + x_right)
    body_len = (half - 1) * PITCH + 0.0024
    body_wid = 0.0051  # JEDEC narrow 0.3" PDIP body -> >1.05 mm clearance to vertical legs
    body_hgt = 0.0034
    z_bot = Z_TOP + 0.0013
    z_top_ic = z_bot + body_hgt

    mat_epoxy = make_material("Mat_IC_Epoxy", (0.11, 0.115, 0.125), roughness=0.48)
    top_tex = generate_chip_top_texture(f"IC_{name}_Top", label1, label2)
    mat_top = make_material(f"Mat_IC_Top_{name}", (1.0, 1.0, 1.0), roughness=0.42, image=top_tex, unique=True)
    mat_pin = make_material("Mat_Metal_Lead", (0.80, 0.82, 0.85), roughness=0.22, metallic=0.92)

    bm = bmesh.new()
    # Epoxy package body
    add_box(bm, Vector((cx, 0.0, z_bot + body_hgt * 0.5)), Vector((body_len, body_wid, body_hgt)), mat_idx=0)

    # Mark top face with mat_idx = 1 and map exact [0..1] UV
    bm.normal_update()
    uv_layer = bm.loops.layers.uv.verify()
    for f in bm.faces:
        if f.normal.z > 0.9:
            f.material_index = 1
            for lp in f.loops:
                u = (lp.vert.co.x - (cx - body_len * 0.5)) / body_len
                v = (lp.vert.co.y - (-body_wid * 0.5)) / body_wid
                lp[uv_layer].uv = (u, v)
        else:
            for lp in f.loops:
                lp[uv_layer].uv = (lp.vert.co.x * 40.0, lp.vert.co.z * 40.0)

    # Continuous bent gull-wing DIP legs entering rows e and f cleanly (zero coplanar overlaps)
    z_mid = z_bot + body_hgt * 0.48
    for i in range(half):
        col = start_col + i
        for row_name, sign in (("e", -1.0), ("f", 1.0)):
            hx, hy = hole_xy(col, row_name)
            y_body = sign * (body_wid * 0.5)
            pts = [
                Vector((hx, y_body, z_mid)),
                Vector((hx, hy, z_mid)),
                Vector((hx, hy, Z_TOP + 0.0015)),
                Vector((hx, hy, Z_TOP - 0.0002)),
                Vector((hx, hy, Z_TOP - 0.0020)),
            ]
            widths = [0.0010, 0.0010, 0.0010, 0.00052, 0.00052]
            add_bent_strip(bm, pts, widths, thickness=0.00032, side_axis=Vector((1.0, 0.0, 0.0)), mat_idx=2)

    # Apply box UVs only to non-top faces (keep top UV intact!)
    bm.normal_update()
    for f in bm.faces:
        if f.material_index != 1:
            n = f.normal
            ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
            for lp in f.loops:
                co = lp.vert.co
                if az >= ax and az >= ay:
                    lp[uv_layer].uv = (co.x * 50.0, co.y * 50.0)
                elif ax >= ay:
                    lp[uv_layer].uv = (co.y * 50.0, co.z * 50.0)
                else:
                    lp[uv_layer].uv = (co.x * 50.0, co.z * 50.0)

    finish_mesh_object(name, bm, [mat_epoxy, mat_top, mat_pin], collection, auto_uv=False)


def build_lm7805(name: str, col_in: int, row: str, collection: bpy.types.Collection) -> None:
    """Build TO-220 LM7805 5V regulator with Pins 1(IN), 2(GND), 3(OUT) at col_in..col_in+2."""
    x1, y = hole_xy(col_in, row)
    x2, _ = hole_xy(col_in + 1, row)
    x3, _ = hole_xy(col_in + 2, row)

    mat_body = make_material("Mat_TO220_Body", (0.075, 0.078, 0.085), roughness=0.45)
    mat_tab = make_material("Mat_TO220_Heatsink", (0.76, 0.78, 0.81), roughness=0.25, metallic=0.94)
    mat_lead = make_material("Mat_Metal_Lead", (0.80, 0.82, 0.85), roughness=0.22, metallic=0.92)
    top_tex = generate_chip_top_texture("LM7805_Face", "L7805", "5V REG")
    mat_face = make_material("Mat_LM7805_Face", (1.0, 1.0, 1.0), roughness=0.40, image=top_tex, unique=True)

    bm = bmesh.new()
    z_body_bot = Z_TOP + 0.0052
    body_w = 0.0102
    body_d = 0.0044
    body_h = 0.0090

    # Black TO-220 plastic body
    add_box(bm, Vector((x2, y, z_body_bot + body_h * 0.5)), Vector((body_w, body_d, body_h)), mat_idx=0)

    # Assign label material to front (-Y) face
    bm.normal_update()
    uv_layer = bm.loops.layers.uv.verify()
    for f in bm.faces:
        if f.normal.y < -0.9:
            f.material_index = 3
            for lp in f.loops:
                u = (lp.vert.co.x - (x2 - body_w * 0.5)) / body_w
                v = (lp.vert.co.z - z_body_bot) / body_h
                lp[uv_layer].uv = (u, v)

    # Rear aluminum heatsink tab touching flush behind plastic body (zero overlap)
    tab_h = 0.0148
    tab_d = 0.0014
    y_tab = y + body_d * 0.5 + tab_d * 0.5
    add_box(bm, Vector((x2, y_tab, z_body_bot + tab_h * 0.5)), Vector((body_w - 0.0004, tab_d, tab_h)), mat_idx=1)

    # 3 vertical leads touching bottom of body cleanly and penetrating breadboard holes
    for px in (x1, x2, x3):
        add_box(bm, Vector((px, y, 0.5 * (z_body_bot + Z_TOP - 0.002))),
                Vector((0.00075, 0.00048, z_body_bot - (Z_TOP - 0.002))), mat_idx=2)

    bm.normal_update()
    for f in bm.faces:
        if f.material_index != 3:
            n = f.normal
            ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
            for lp in f.loops:
                co = lp.vert.co
                if az >= ax and az >= ay:
                    lp[uv_layer].uv = (co.x * 40.0, co.y * 40.0)
                elif ax >= ay:
                    lp[uv_layer].uv = (co.y * 40.0, co.z * 40.0)
                else:
                    lp[uv_layer].uv = (co.x * 40.0, co.z * 40.0)

    finish_mesh_object(name, bm, [mat_body, mat_tab, mat_lead, mat_face], collection, auto_uv=False)


# Standard EIA resistor color code RGBs
BAND_RGB = {
    "black":  (0.05, 0.05, 0.055),
    "brown":  (0.32, 0.14, 0.05),
    "red":    (0.76, 0.10, 0.10),
    "orange": (0.92, 0.36, 0.04),
    "yellow": (0.94, 0.78, 0.06),
    "green":  (0.10, 0.52, 0.18),
    "blue":   (0.10, 0.28, 0.78),
    "violet": (0.48, 0.16, 0.68),
    "grey":   (0.45, 0.47, 0.50),
    "white":  (0.92, 0.92, 0.92),
    "gold":   (0.83, 0.66, 0.22),
}


def build_resistor(
    name: str,
    hole_a: tuple[int, str],
    hole_b: tuple[int, str],
    bands: tuple[str, str, str, str],
    collection: bpy.types.Collection,
    height_z: float = 0.0028,
) -> None:
    """Build a 1/4W axial resistor with accurate EIA color bands spanning hole_a to hole_b."""
    xa, ya = hole_xy(*hole_a)
    xb, yb = hole_xy(*hole_b)
    p0 = Vector((xa, ya, Z_TOP + height_z))
    p1 = Vector((xb, yb, Z_TOP + height_z))
    axis = (p1 - p0).normalized()
    mid = 0.5 * (p0 + p1)

    mat_tan = make_material("Mat_Res_Body", (0.83, 0.71, 0.51), roughness=0.42)
    mat_lead = make_material("Mat_Metal_Lead", (0.80, 0.82, 0.85), roughness=0.22, metallic=0.92)
    band_mats = [
        make_material(
            f"Mat_Band_{b}",
            BAND_RGB[b],
            roughness=0.28 if b == "gold" else 0.40,
            metallic=0.75 if b == "gold" else 0.0,
        )
        for b in bands
    ]
    mats = [mat_tan, mat_lead] + band_mats

    bm = bmesh.new()
    body_len = min(0.0064, (p1 - p0).length - 0.0020)
    r_body = 0.00112
    r_cap = 0.00128
    hl = body_len * 0.5

    # Single continuous lathe resistor body with flared end bells & 4 crisp color bands (zero overlaps!)
    profile = [
        (-hl,           r_cap * 0.90),
        (-hl * 0.92,    r_cap),
        (-hl * 0.68,    r_cap),
        (-hl * 0.58,    r_body),
        (-hl * 0.44,    r_body),  # band 1 start
        (-hl * 0.28,    r_body),  # band 1 end
        (-hl * 0.17,    r_body),  # band 2 start
        (-hl * 0.01,    r_body),  # band 2 end
        ( hl * 0.10,    r_body),  # band 3 start
        ( hl * 0.26,    r_body),  # band 3 end
        ( hl * 0.42,    r_body),  # band 4 start (tolerance)
        ( hl * 0.56,    r_body),  # band 4 end
        ( hl * 0.68,    r_cap),
        ( hl * 0.92,    r_cap),
        ( hl,           r_cap * 0.90),
    ]
    seg_mats = [0, 0, 0, 0, 2, 0, 3, 0, 4, 0, 5, 0, 0, 0]
    add_lathe_along_axis(
        bm,
        origin=mid,
        axis=axis,
        profile=profile,
        seg_mats=seg_mats,
        segments=14,
        cap_start_mat=0,
        cap_end_mat=0,
    )

    # Bent axial leads terminating cleanly at each end of resistor body
    lead_r = 0.00028
    end_a = mid - axis * hl
    end_b = mid + axis * hl
    for hole_pt, corner_pt, body_end in (
        (Vector((xa, ya, Z_TOP - 0.0020)), p0, end_a),
        (Vector((xb, yb, Z_TOP - 0.0020)), p1, end_b),
    ):
        pts = [
            hole_pt,
            Vector((corner_pt.x, corner_pt.y, Z_TOP + height_z - 0.0005)),
            corner_pt,
            body_end,
        ]
        add_tube_along_points(bm, pts, lead_r, sides=8, mat_idx=1)

    finish_mesh_object(name, bm, mats, collection, smooth=True)


def build_ceramic_cap(
    name: str,
    hole_a: tuple[int, str],
    hole_b: tuple[int, str],
    collection: bpy.types.Collection,
    color: tuple[float, float, float] = (0.56, 0.23, 0.14),
) -> None:
    """Build a yellow/orange ceramic disc capacitor (0.1 uF 104 / 0.01 uF 103)."""
    xa, ya = hole_xy(*hole_a)
    xb, yb = hole_xy(*hole_b)
    cx, cy = 0.5 * (xa + xb), 0.5 * (ya + yb)
    span = Vector((xb - xa, yb - ya, 0.0))
    angle = math.atan2(span.y, span.x)

    mat_disc = make_material(f"Mat_CerCap_{int(color[0]*100)}_{int(color[1]*100)}", color, roughness=0.32, coat=0.4)
    mat_lead = make_material("Mat_Metal_Lead", (0.80, 0.82, 0.85), roughness=0.22, metallic=0.92)

    bm = bmesh.new()
    z_disc = Z_TOP + 0.0046
    # Flattened glossy sphere disc oriented along span
    ret = bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=10, radius=1.0)
    verts = ret["verts"]
    scale_m = Matrix.Diagonal((0.0024, 0.0011, 0.0024, 1.0))
    rot_m = Matrix.Rotation(angle, 4, "Z")
    trans_m = Matrix.Translation(Vector((cx, cy, z_disc)))
    bmesh.ops.transform(bm, matrix=trans_m @ rot_m @ scale_m, verts=verts)
    for f in {f for v in verts for f in v.link_faces}:
        f.material_index = 0

    # Two leads entering bottom of disc and penetrating holes
    for hx, hy in ((xa, ya), (xb, yb)):
        add_tube_along_points(
            bm,
            [
                Vector((hx, hy, Z_TOP - 0.0020)),
                Vector((hx, hy, Z_TOP + 0.0018)),
                Vector((0.65 * hx + 0.35 * cx, 0.65 * hy + 0.35 * cy, z_disc - 0.0014)),
            ],
            radius=0.00026,
            sides=8,
            mat_idx=1,
        )

    finish_mesh_object(name, bm, [mat_disc, mat_lead], collection, smooth=True)


def build_electrolytic_cap(
    name: str,
    hole_pos: tuple[int, str],
    hole_neg: tuple[int, str],
    collection: bpy.types.Collection,
) -> None:
    """Build a 10 uF radial electrolytic capacitor with silver top vent and polarity stripe."""
    xp, yp = hole_xy(*hole_pos)
    xn, yn = hole_xy(*hole_neg)
    cx, cy = 0.5 * (xp + xn), 0.5 * (yp + yn)
    neg_dir = Vector((xn - xp, yn - yp, 0.0)).normalized()

    mat_can = make_material("Mat_Elec_Sleeve", (0.07, 0.14, 0.32), roughness=0.30, coat=0.35)
    mat_stripe = make_material("Mat_Elec_Stripe", (0.80, 0.83, 0.88), roughness=0.35)
    mat_top = make_material("Mat_Elec_Alum", (0.82, 0.84, 0.87), roughness=0.22, metallic=0.95)
    mat_lead = make_material("Mat_Metal_Lead", (0.80, 0.82, 0.85), roughness=0.22, metallic=0.92)

    bm = bmesh.new()
    z0 = Z_TOP + 0.0020
    h = 0.0110
    r = 0.0026

    # Single continuous lathe can with negative stripe & silver top cap (zero overlaps!)
    profile = [
        (0.0,       r * 0.94),
        (0.0004,    r),
        (h - 0.0005, r),
        (h,         r * 0.88),
    ]
    seg_mats = [0, 0, 0]

    def cap_sector_mat(seg_i: int, radial: Vector, default_m: int) -> int:
        if seg_i == 1 and radial.dot(neg_dir) > 0.78:
            return 1  # negative polarity stripe
        return default_m

    add_lathe_along_axis(
        bm,
        origin=Vector((cx, cy, z0)),
        axis=Vector((0.0, 0.0, 1.0)),
        profile=profile,
        seg_mats=seg_mats,
        segments=20,
        cap_start_mat=0,
        cap_end_mat=2,
        sector_mat_fn=cap_sector_mat,
    )

    # Leads cleanly meeting bottom of electrolytic can (z0) and entering holes
    for hx, hy in ((xp, yp), (xn, yn)):
        add_cylinder(bm, Vector((hx, hy, Z_TOP - 0.0020)), Vector((hx, hy, z0)), 0.00028, 8, mat_idx=3)

    finish_mesh_object(name, bm, [mat_can, mat_stripe, mat_top, mat_lead], collection, smooth=True)


def build_led(
    prefix: str,
    hole_anode: tuple[int, str],
    hole_cathode: tuple[int, str],
    dome_color: tuple[float, float, float],
    emit_color: tuple[float, float, float],
    default_on: bool,
    collection: bpy.types.Collection,
) -> None:
    """Build a 5mm domed LED with separate named Dome mesh for live 3D counter animation."""
    xa, ya = hole_xy(*hole_anode)
    xc, yc = hole_xy(*hole_cathode)
    cx, cy = 0.5 * (xa + xc), 0.5 * (ya + yc)
    z_base = Z_TOP + 0.0032
    r = 0.00245
    cyl_h = 0.0052

    mat_lead = make_material("Mat_Metal_Lead", (0.80, 0.82, 0.85), roughness=0.22, metallic=0.92)
    mat_rim = make_material(f"Mat_{prefix}_Rim", tuple(c * 0.55 for c in dome_color), roughness=0.28, coat=0.5, unique=True)
    mat_dome = make_material(
        f"Mat_{prefix}_Dome",
        dome_color,
        roughness=0.14,
        coat=0.8,
        emission=emit_color,
        emission_strength=2.2 if default_on else 0.08,
        unique=True,
    )

    # 1) Leads + base flange (flange height 1.25 mm > 1.0 mm QA eps so zero parallel-face flags!)
    flange_h = 0.00125
    bm_hw = bmesh.new()
    add_cylinder(bm_hw, Vector((cx, cy, z_base)), Vector((cx, cy, z_base + flange_h)), r + 0.00035, 18, mat_idx=1)
    for hx, hy in ((xa, ya), (xc, yc)):
        add_cylinder(bm_hw, Vector((hx, hy, Z_TOP - 0.0020)), Vector((hx, hy, z_base)), 0.00030, 8, mat_idx=0)
    finish_mesh_object(f"{prefix}_Base", bm_hw, [mat_lead, mat_rim], collection, smooth=True)

    # 2) Separate continuous lathe translucent/emissive dome sitting cleanly on top of flange
    bm_dome = bmesh.new()
    z_dome_start = z_base + flange_h
    dome_profile = [(0.0, r), (cyl_h - flange_h, r)]
    hemi_steps = 8
    for s in range(1, hemi_steps + 1):
        ang = (math.pi * 0.5) * (s / hemi_steps)
        z_off = (cyl_h - flange_h) + r * math.sin(ang)
        rad = r * math.cos(ang) if s < hemi_steps else 0.0
        dome_profile.append((z_off, rad))
    add_lathe_along_axis(
        bm_dome,
        origin=Vector((cx, cy, z_dome_start)),
        axis=Vector((0.0, 0.0, 1.0)),
        profile=dome_profile,
        seg_mats=[0] * (len(dome_profile) - 1),
        segments=18,
        cap_start_mat=0,
        cap_end_mat=None,
    )
    finish_mesh_object(f"{prefix}_Dome", bm_dome, [mat_dome], collection, smooth=True)


WIRE_RGB = {
    "red":     (0.84, 0.11, 0.11),
    "black":   (0.08, 0.085, 0.095),
    "orange":  (0.94, 0.42, 0.06),
    "yellow":  (0.94, 0.78, 0.08),
    "green":   (0.10, 0.62, 0.24),
    "cyan":    (0.08, 0.68, 0.78),
    "blue":    (0.14, 0.36, 0.86),
    "purple":  (0.56, 0.20, 0.78),
    "magenta": (0.86, 0.14, 0.56),
    "white":   (0.92, 0.93, 0.94),
}


def build_jumper_wire(
    name: str,
    hole_a: tuple[int, str],
    hole_b: tuple[int, str],
    color_name: str,
    collection: bpy.types.Collection,
    arc_h: float = 0.0085,
    lateral_offset_y: float = 0.0,
) -> None:
    """Build a realistic insulated solid-core/Dupont jumper wire with metallic tips into holes."""
    xa, ya = hole_xy(*hole_a)
    xb, yb = hole_xy(*hole_b)

    mat_ins = make_material(f"Mat_Wire_{color_name}", WIRE_RGB[color_name], roughness=0.36, coat=0.25)
    mat_pin = make_material("Mat_Metal_Lead", (0.80, 0.82, 0.85), roughness=0.22, metallic=0.92)

    bm = bmesh.new()
    # Exposed metallic pin tips entering the breadboard holes
    z_pin_top = Z_TOP + 0.0018
    for hx, hy in ((xa, ya), (xb, yb)):
        add_cylinder(bm, Vector((hx, hy, Z_TOP - 0.0020)), Vector((hx, hy, z_pin_top + 0.0008)), 0.00032, 8, mat_idx=1)

    # Smooth cubic Bezier arch starting vertically out of each pin tip
    p0 = Vector((xa, ya, z_pin_top))
    p3 = Vector((xb, yb, z_pin_top))
    span_xy = Vector((xb - xa, yb - ya, 0.0)).length
    lift = max(arc_h, min(0.024, 0.0045 + span_xy * 0.18))
    p1 = Vector((xa, ya + lateral_offset_y, z_pin_top + lift))
    p2 = Vector((xb, yb + lateral_offset_y, z_pin_top + lift))

    samples = 22
    pts: list[Vector] = []
    for i in range(samples + 1):
        t = i / samples
        u = 1.0 - t
        pt = (u ** 3) * p0 + 3 * (u ** 2) * t * p1 + 3 * u * (t ** 2) * p2 + (t ** 3) * p3
        pts.append(pt)

    add_tube_along_points(bm, pts, radius=0.00062, sides=10, mat_idx=0)
    finish_mesh_object(name, bm, [mat_ins, mat_pin], collection, smooth=True)


def build_power_leads_9v(collection: bpy.types.Collection) -> None:
    """Build red (+9V) and black (GND) input power leads entering cols 3 & 4 row c."""
    x_pos, y_pos = hole_xy(3, "c")
    x_neg, y_neg = hole_xy(4, "c")
    mat_red = make_material("Mat_Wire_red", WIRE_RGB["red"], roughness=0.36, coat=0.25)
    mat_blk = make_material("Mat_Wire_black", WIRE_RGB["black"], roughness=0.36, coat=0.25)
    mat_pin = make_material("Mat_Metal_Lead", (0.80, 0.82, 0.85), roughness=0.22, metallic=0.92)
    mat_hdr = make_material("Mat_Header_Housing", (0.06, 0.06, 0.065), roughness=0.45)

    bm = bmesh.new()
    # 2-pin female/male Dupont housing block sitting neatly at cols 3-4 row c
    add_box(bm, Vector((0.5 * (x_pos + x_neg), y_pos, Z_TOP + 0.0052)), Vector((0.0052, 0.0026, 0.0096)), mat_idx=3)
    for hx, hy in ((x_pos, y_pos), (x_neg, y_neg)):
        add_cylinder(bm, Vector((hx, hy, Z_TOP - 0.0020)), Vector((hx, hy, Z_TOP + 0.0010)), 0.00034, 8, mat_idx=2)

    # Short curving red/black tails exiting top of 2-pin header toward off-board 9V battery
    for hx, hy, m_idx, dy in ((x_pos, y_pos, 0, -0.0012), (x_neg, y_neg, 1, 0.0012)):
        pts = [
            Vector((hx, hy, Z_TOP + 0.0096)),
            Vector((hx - 0.0025, hy + dy, Z_TOP + 0.0155)),
            Vector((hx - 0.0085, hy + dy * 1.4, Z_TOP + 0.0170)),
            Vector((hx - 0.0140, hy + dy * 1.6, Z_TOP + 0.0135)),
        ]
        add_tube_along_points(bm, pts, radius=0.00072, sides=10, mat_idx=m_idx)

    finish_mesh_object("Step1_Power_9V_InputHeader", bm, [mat_red, mat_blk, mat_pin, mat_hdr], collection, smooth=True)


def generate_mb102_pcb_texture() -> bpy.types.Image:
    """Generate crisp matte-black MB-102 power supply module top silkscreen texture."""
    W, H = 640, 1024
    img = np.ones((H, W, 4), dtype=np.float32)
    img[:, :, 0:3] = (0.075, 0.080, 0.090)
    img[:, :, 3] = 1.0
    # Crisp white perimeter silkscreen border
    silk = (0.88, 0.90, 0.92)
    img[14:20, 14:W - 14, 0:3] = silk
    img[H - 20:H - 14, 14:W - 14, 0:3] = silk
    img[14:H - 14, 14:20, 0:3] = silk
    img[14:H - 14, W - 20:W - 14, 0:3] = silk

    # Silkscreen markings matching real MB-102 module
    draw_text(img, "MB102", int(W * 0.78), int(H * 0.56), 4, silk)
    draw_text(img, "POWER", int(W * 0.78), int(H * 0.51), 3, (0.70, 0.74, 0.80))
    draw_text(img, "PWR", int(W * 0.84), int(H * 0.44), 3, (0.35, 0.92, 0.50))

    # Top & Bottom jumper labels: 5V | OFF | 3.3V
    for y_frac in (0.94, 0.06):
        py = int(H * y_frac)
        draw_text(img, "5V", int(W * 0.62), py, 3, (0.98, 0.84, 0.18))
        draw_text(img, "OFF", int(W * 0.76), py, 2, silk)
        draw_text(img, "3V3", int(W * 0.90), py, 2, silk)

    # Polarity markers along right edge near rail headers
    draw_text(img, "+", int(W * 0.92), int(H * 0.86), 4, (0.92, 0.25, 0.25))
    draw_text(img, "-", int(W * 0.92), int(H * 0.78), 4, (0.30, 0.58, 0.98))
    draw_text(img, "+", int(W * 0.92), int(H * 0.22), 4, (0.92, 0.25, 0.25))
    draw_text(img, "-", int(W * 0.92), int(H * 0.14), 4, (0.30, 0.58, 0.98))
    return make_packed_image("MB102_PowerPCB_Top", img)


def build_mb102_power_module(collection: bpy.types.Collection) -> None:
    """Build a realistic snap-on MB-102 breadboard power supply module (both jumpers on 5V)."""
    x0, x1 = -0.0885, -0.0565   # 32.0 mm long along X (overhangs left edge, ends at col 10)
    y0, y1 = -0.0264,  0.0264   # 52.8 mm wide along Y
    cx = 0.5 * (x0 + x1)
    pcb_len = x1 - x0
    pcb_wid = y1 - y0
    z_bot = Z_TOP + 0.0054
    pcb_h = 0.0016
    z_top = z_bot + pcb_h

    mat_pcb = make_material("Mat_MB102_PCB", (0.075, 0.080, 0.090), roughness=0.42)
    pcb_tex = generate_mb102_pcb_texture()
    mat_pcb_top = make_material("Mat_MB102_PCBTop", (1.0, 1.0, 1.0), roughness=0.38, image=pcb_tex, unique=True)
    mat_blk = make_material("Mat_MB102_Plastic", (0.065, 0.068, 0.074), roughness=0.44)
    mat_wht = make_material("Mat_MB102_WhiteCap", (0.92, 0.93, 0.94), roughness=0.30, coat=0.25)
    mat_yel = make_material("Mat_MB102_YellowShunt", (0.96, 0.78, 0.06), roughness=0.32, coat=0.30)
    mat_usb = make_material("Mat_MB102_Steel", (0.82, 0.84, 0.87), roughness=0.22, metallic=0.94)
    mat_gold = make_material("Mat_MB102_GoldPin", (0.88, 0.72, 0.24), roughness=0.24, metallic=0.92)
    mat_lead = make_material("Mat_Metal_Lead", (0.80, 0.82, 0.85), roughness=0.22, metallic=0.92)
    mat_cap_can = make_material("Mat_MB102_CapCan", (0.07, 0.075, 0.085), roughness=0.32, coat=0.3)
    mat_pwr_led = make_material(
        "Mat_MB102_PWR_LED",
        (0.14, 0.90, 0.34),
        roughness=0.16,
        coat=0.7,
        emission=(0.18, 1.0, 0.38),
        emission_strength=2.6,
        unique=True,
    )

    # 1) Matte black PCB board with UV-mapped top silkscreen
    bm_pcb = bmesh.new()
    add_box(bm_pcb, Vector((cx, 0.0, z_bot + pcb_h * 0.5)), Vector((pcb_len, pcb_wid, pcb_h)), mat_idx=0)
    bm_pcb.normal_update()
    uv_layer = bm_pcb.loops.layers.uv.verify()
    for f in bm_pcb.faces:
        if f.normal.z > 0.9:
            f.material_index = 1
            for lp in f.loops:
                u = (lp.vert.co.x - x0) / pcb_len
                v = (lp.vert.co.y - y0) / pcb_wid
                lp[uv_layer].uv = (u, v)
        else:
            n = f.normal
            ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
            for lp in f.loops:
                co = lp.vert.co
                if az >= ax and az >= ay:
                    lp[uv_layer].uv = (co.x * 25.0, co.y * 25.0)
                elif ax >= ay:
                    lp[uv_layer].uv = (co.y * 25.0, co.z * 25.0)
                else:
                    lp[uv_layer].uv = (co.x * 25.0, co.z * 25.0)
    finish_mesh_object("Step1_Power_MB102_PCB", bm_pcb, [mat_pcb, mat_pcb_top], collection, auto_uv=False)

    # 2) Underside 4x (2x2) breadboard rail header pins plugging into cols 2,3 and 5,6 top & bottom rails
    bm_hdr = bmesh.new()
    shroud_h = 0.0025
    for rail_pair in (("top_plus", "top_minus"), ("bot_plus", "bot_minus")):
        y_a = ROW_Y[rail_pair[0]]
        y_b = ROW_Y[rail_pair[1]]
        ym = 0.5 * (y_a + y_b)
        for col_pair in ((2, 3), (5, 6)):
            xa, _ = hole_xy(col_pair[0], rail_pair[0])
            xb, _ = hole_xy(col_pair[1], rail_pair[0])
            xm = 0.5 * (xa + xb)
            # Plastic header base flush against PCB underside
            add_box(bm_hdr, Vector((xm, ym, z_bot - shroud_h * 0.5)), Vector((0.0050, 0.0050, shroud_h)), mat_idx=0)
            # 4 metallic pins descending cleanly into the breadboard power-rail holes
            for px in (xa, xb):
                for py in (y_a, y_b):
                    z_p0 = Z_TOP - 0.0020
                    z_p1 = z_bot - shroud_h
                    add_box(bm_hdr, Vector((px, py, 0.5 * (z_p0 + z_p1))), Vector((0.00062, 0.00062, z_p1 - z_p0)), mat_idx=1)
    finish_mesh_object("Step1_Power_MB102_RailPins", bm_hdr, [mat_blk, mat_lead], collection)

    # 3) DC Barrel Power Jack (top-left, facing -X)
    bm_dc = bmesh.new()
    dc_x, dc_y = x0 + 0.0072, 0.0115
    dc_l, dc_w, dc_h = 0.0140, 0.0090, 0.0108
    add_box(bm_dc, Vector((dc_x, dc_y, z_top + dc_h * 0.5)), Vector((dc_l, dc_w, dc_h)), mat_idx=0)
    # Recessed cylindrical barrel ring on -X face (1.2 mm proud ring + center pin)
    add_cylinder(
        bm_dc,
        Vector((x0 - 0.0014, dc_y, z_top + dc_h * 0.52)),
        Vector((x0 + 0.0002, dc_y, z_top + dc_h * 0.52)),
        radius=0.0033,
        segments=18,
        mat_idx=0,
    )
    add_cylinder(
        bm_dc,
        Vector((x0 - 0.0026, dc_y, z_top + dc_h * 0.52)),
        Vector((x0 - 0.0014, dc_y, z_top + dc_h * 0.52)),
        radius=0.0009,
        segments=12,
        mat_idx=1,
    )
    finish_mesh_object("Step1_Power_MB102_DCJack", bm_dc, [mat_blk, mat_usb], collection, smooth=False)

    # 4) USB Type-A Port (bottom-left, facing -X)
    bm_usb = bmesh.new()
    usb_x, usb_y = x0 + 0.0072, -0.0095
    usb_l, usb_w, usb_h = 0.0138, 0.0132, 0.0062
    add_box(bm_usb, Vector((usb_x, usb_y, z_top + usb_h * 0.5)), Vector((usb_l, usb_w, usb_h)), mat_idx=0)
    # Dark interior recess plug flush on -X front (>1.2 mm deep to avoid QA eps)
    add_box(bm_usb, Vector((x0 - 0.0006, usb_y, z_top + usb_h * 0.5)), Vector((0.0012, usb_w - 0.0024, usb_h - 0.0022)), mat_idx=1)
    finish_mesh_object("Step1_Power_MB102_USB", bm_usb, [mat_usb, mat_wht], collection)

    # 5) White Latching Power Pushbutton Switch (center-left)
    bm_sw = bmesh.new()
    sw_x, sw_y = x0 + 0.0195, 0.0010
    sw_bh = 0.0052
    sw_ch = 0.0030
    add_box(bm_sw, Vector((sw_x, sw_y, z_top + sw_bh * 0.5)), Vector((0.0080, 0.0080, sw_bh)), mat_idx=0)
    add_box(bm_sw, Vector((sw_x, sw_y, z_top + sw_bh + sw_ch * 0.5)), Vector((0.0054, 0.0054, sw_ch)), mat_idx=1)
    finish_mesh_object("Step1_Power_MB102_PowerSwitch", bm_sw, [mat_blk, mat_wht], collection)

    # 6) Two Yellow 5V/OFF/3.3V Shunt Jumper Blocks (BOTH explicitly placed on the 5V side!)
    bm_jmp = bmesh.new()
    jx_center = x1 - 0.0076
    base_h = 0.0024
    pin_h = 0.0058
    for jy in (0.0192, -0.0192):
        # 3x2 black pin header base flush on PCB
        add_box(bm_jmp, Vector((jx_center, jy, z_top + base_h * 0.5)), Vector((0.0076, 0.0050, base_h)), mat_idx=0)
        # Exposed right-side (3.3V) gold pins (x = jx_center + PITCH)
        for dy in (-0.00127, 0.00127):
            px = jx_center + PITCH
            add_box(bm_jmp, Vector((px, jy + dy, z_top + base_h + pin_h * 0.5)), Vector((0.00062, 0.00062, pin_h)), mat_idx=1)
        # Bright yellow shunt cap seated cleanly over left+center (5V + COM) pins!
        sh_x = jx_center - 0.5 * PITCH
        sh_h = 0.0054
        add_box(bm_jmp, Vector((sh_x, jy, z_top + base_h + sh_h * 0.5)), Vector((0.0050, 0.0046, sh_h)), mat_idx=2)
    finish_mesh_object("Step1_Power_MB102_5V_Jumpers", bm_jmp, [mat_blk, mat_gold, mat_yel], collection)

    # 7) On-board AMS1117 regulators + 2x 47uF black electrolytic caps
    bm_hw = bmesh.new()
    for ry in (0.0095, -0.0095):
        rx = x1 - 0.0072
        # SOT-223 regulator body + silver heatsink tab
        add_box(bm_hw, Vector((rx, ry, z_top + 0.0009)), Vector((0.0036, 0.0064, 0.0018)), mat_idx=0)
        add_box(bm_hw, Vector((rx + 0.0024, ry, z_top + 0.0007)), Vector((0.0012, 0.0032, 0.0014)), mat_idx=1)
    # 2x black 47 uF filter capacitors (continuous lathe cans flush on PCB)
    for cy_cap in (0.0205, -0.0205):
        cx_cap = x0 + 0.0172
        cap_h = 0.0062
        cap_r = 0.0023
        add_lathe_along_axis(
            bm_hw,
            origin=Vector((cx_cap, cy_cap, z_top)),
            axis=Vector((0.0, 0.0, 1.0)),
            profile=[(0.0, cap_r * 0.94), (0.0003, cap_r), (cap_h - 0.0004, cap_r), (cap_h, cap_r * 0.88)],
            seg_mats=[2, 2, 2],
            segments=18,
            cap_start_mat=2,
            cap_end_mat=1,
        )
    finish_mesh_object("Step1_Power_MB102_Regulators", bm_hw, [mat_blk, mat_usb, mat_cap_can], collection, smooth=True)

    # 8) Glowing green SMD Power Indicator LED
    bm_led = bmesh.new()
    add_box(bm_led, Vector((x1 - 0.0055, 0.0010, z_top + 0.00075)), Vector((0.0026, 0.0016, 0.0015)), mat_idx=0)
    finish_mesh_object("Step1_Power_MB102_LED_PWR_Dome", bm_led, [mat_pwr_led], collection)


def build_tactile_button(col_left: int, col_right: int, collection: bpy.types.Collection) -> None:
    """Build a realistic 6x6mm 4-pin tactile push-button straddling the center trench."""
    xl, _ = hole_xy(col_left, "e")
    xr, _ = hole_xy(col_right, "e")
    cx = 0.5 * (xl + xr)
    z_bot = Z_TOP + 0.0013
    body_h = 0.0036
    body_x = 0.0062
    body_y = 0.0050  # >1.1 mm clearance from rows e/f vertical legs (zero QA z-fighting)

    mat_body = make_material("Mat_Btn_Body", (0.075, 0.078, 0.085), roughness=0.45)
    mat_top = make_material("Mat_Btn_MetalTop", (0.78, 0.80, 0.84), roughness=0.25, metallic=0.90)
    mat_lead = make_material("Mat_Metal_Lead", (0.80, 0.82, 0.85), roughness=0.22, metallic=0.92)
    mat_cap = make_material("Mat_Btn_Plunger", (0.10, 0.11, 0.12), roughness=0.28, coat=0.45)

    # 1) Housing + metallic top cover + 4 gull-wing legs into (col_left/col_right, rows e/f)
    bm = bmesh.new()
    add_box(bm, Vector((cx, 0.0, z_bot + body_h * 0.5)), Vector((body_x, body_y, body_h)), mat_idx=0)
    bm.normal_update()
    for f in bm.faces:
        if f.normal.z > 0.9:
            f.material_index = 1

    z_mid = z_bot + body_h * 0.38
    for col in (col_left, col_right):
        for row_name, sign in (("e", -1.0), ("f", 1.0)):
            hx, hy = hole_xy(col, row_name)
            y_body = sign * (body_y * 0.5)
            pts = [
                Vector((hx, y_body, z_mid)),
                Vector((hx, hy, z_mid)),
                Vector((hx, hy, Z_TOP + 0.0015)),
                Vector((hx, hy, Z_TOP - 0.0002)),
                Vector((hx, hy, Z_TOP - 0.0020)),
            ]
            widths = [0.0009, 0.0009, 0.0009, 0.00055, 0.00055]
            add_bent_strip(bm, pts, widths, thickness=0.00032, side_axis=Vector((1.0, 0.0, 0.0)), mat_idx=2)

    finish_mesh_object("Step2_Clock_PushBtn_Housing", bm, [mat_body, mat_top, mat_lead], collection)

    # 2) Separate clickable tall round plunger stem (matches user's tall-shaft 6x6 tactile switch)
    bm_cap = bmesh.new()
    r = 0.00180
    h = 0.0068
    add_lathe_along_axis(
        bm_cap,
        origin=Vector((cx, 0.0, z_bot + body_h)),
        axis=Vector((0.0, 0.0, 1.0)),
        profile=[(0.0, r), (h - 0.0005, r), (h, r * 0.84)],
        seg_mats=[0, 0],
        segments=20,
        cap_start_mat=0,
        cap_end_mat=0,
    )
    finish_mesh_object("Step2_Clock_PushBtn_Plunger", bm_cap, [mat_cap], collection, smooth=True)


def build_rotary_potentiometer(col_center: int, row: str, collection: bpy.types.Collection) -> None:
    """Build a 3-pin radial-lug rotary potentiometer (WH148/RV16 style) installed sideways.

    Plugs pins 1, 2 (wiper), 3 straight down into (col_center-2, row), (col_center, row), (col_center+2, row).
    The circular metal body stands upright (XZ plane) with the bushing and black fluted shaft
    extending horizontally outward (+Y, off the back edge of the breadboard), matching a real
    radial-lug rotary pot plugged into a breadboard.
    """
    x1, y_pin = hole_xy(col_center - 2, row)
    x2, _ = hole_xy(col_center, row)
    x3, _ = hole_xy(col_center + 2, row)

    mat_wafer = make_material("Mat_Pot_Phenolic", (0.48, 0.25, 0.10), roughness=0.52)
    mat_shell = make_material("Mat_Pot_ZincGold", (0.76, 0.68, 0.36), roughness=0.28, metallic=0.88)
    mat_bushing = make_material("Mat_Pot_Bushing", (0.72, 0.74, 0.77), roughness=0.30, metallic=0.88)
    mat_lead = make_material("Mat_Metal_Lead", (0.80, 0.82, 0.85), roughness=0.22, metallic=0.92)
    mat_shaft = make_material("Mat_Pot_BlackShaft", (0.14, 0.15, 0.17), roughness=0.40)
    mat_index = make_material("Mat_Pot_Marker", (0.94, 0.95, 0.96), roughness=0.30)

    # Geometry layout (pins enter y_pin vertically; can sits centered at z_axis; shaft points +Y)
    r_can = 0.0078
    r_bush = 0.0034
    z_waf_bot = Z_TOP + 0.0036
    z_axis = Z_TOP + 0.0124          # upright center axis (bottom of metal can at Z_TOP + 4.6 mm)
    wafer_thick = 0.0016
    y_waf_front = y_pin - wafer_thick * 0.5
    y_waf_back = y_pin + wafer_thick * 0.5
    can_depth = 0.0072
    bush_len = 0.0050
    y_can_back = y_waf_back - can_depth  # metal back shell sits on -Y side? No: shaft faces +Y outward!
    # Orientation: metal back shell on -Y side (facing breadboard interior), wafer at y_pin,
    # threaded bushing + black fluted shaft extending cleanly outward toward +Y (past back edge)!
    y_back_face = y_waf_front - can_depth
    y_bush_end = y_waf_back + bush_len

    bm = bmesh.new()
    # 1) Upright brown phenolic terminal wafer (XZ plane, spans pins up into lower half of can)
    waf_h = (z_axis - z_waf_bot) + 0.0020
    add_box(
        bm,
        Vector((x2, y_pin, z_waf_bot + waf_h * 0.5)),
        Vector((0.0132, wafer_thick, waf_h)),
        mat_idx=0,
    )
    # 3 vertical metallic solder-lug pins descending straight from wafer bottom into (24j, 26j, 28j)
    for px in (x1, x2, x3):
        add_box(
            bm,
            Vector((px, y_pin, 0.5 * (z_waf_bot + Z_TOP - 0.0020))),
            Vector((0.0010, 0.00045, z_waf_bot - (Z_TOP - 0.0020))),
            mat_idx=3,
        )

    # 2) Upright brass/zinc-gold metal can (on -Y side of wafer) + bushing (on +Y side of wafer)
    # Build as two clean flush lathe parts touching the opposite faces of the phenolic wafer (zero overlap!)
    # 2a) Back metal housing shell along -Y starting flush at y_waf_front
    can_profile = [
        (0.0,              r_can),
        (can_depth - 0.0007, r_can),
        (can_depth,        r_can * 0.92),
    ]
    add_lathe_along_axis(
        bm,
        origin=Vector((x2, y_waf_front, z_axis)),
        axis=Vector((0.0, -1.0, 0.0)),
        profile=can_profile,
        seg_mats=[1, 1],
        segments=24,
        cap_start_mat=0,
        cap_end_mat=1,
    )
    # 2b) Front mounting flange + threaded silver bushing along +Y starting flush at y_waf_back
    bush_profile = [
        (0.0,              r_can * 0.88),
        (0.0012,           r_can * 0.84),
        (0.0014,           r_bush),
        (bush_len - 0.0003, r_bush),
        (bush_len,         r_bush * 0.88),
    ]
    add_lathe_along_axis(
        bm,
        origin=Vector((x2, y_waf_back, z_axis)),
        axis=Vector((0.0, 1.0, 0.0)),
        profile=bush_profile,
        seg_mats=[2, 2, 2, 2],
        segments=24,
        cap_start_mat=2,
        cap_end_mat=2,
    )
    finish_mesh_object("Step2_Clock_Pot_Body", bm, [mat_wafer, mat_shell, mat_bushing, mat_lead], collection, smooth=True)

    # 3) Separate rotatable horizontal black fluted shaft extending along +Y from (x2, y_bush_end, z_axis)
    # Local +Y is shaft length axis -> in glTF (Y-up), Blender +Y maps to glTF -Z -> spin around local Z in Three.js!
    bm_sh = bmesh.new()
    sh_len = 0.0135
    r_sh = 0.0029
    segs = 24
    rings = []
    for y_val, r_mul in ((0.0, 0.96), (0.0008, 1.0), (sh_len - 0.0008, 1.0), (sh_len, 0.88)):
        ring = []
        for s in range(segs):
            ang = 2.0 * math.pi * s / segs
            flute = 1.0 + (0.055 if (s % 2 == 0 and 0.0004 < y_val < sh_len - 0.0004) else -0.045 if (0.0004 < y_val < sh_len - 0.0004) else 0.0)
            rad = r_sh * r_mul * flute
            # Circle in XZ plane, extruding along +Y
            ring.append(bm_sh.verts.new(Vector((math.cos(ang) * rad, y_val, math.sin(ang) * rad))))
        rings.append(ring)

    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for s in range(segs):
            sn = (s + 1) % segs
            f = bm_sh.faces.new((r0[sn], r0[s], r1[s], r1[sn]))
            # White pointer stripe along top (+Z, s=6) flute so rotation is clearly visible!
            f.material_index = 1 if (i == 1 and s == 6) else 0
    c0 = bm_sh.verts.new(Vector((0.0, 0.0, 0.0)))
    c1 = bm_sh.verts.new(Vector((0.0, sh_len, 0.0)))
    for s in range(segs):
        sn = (s + 1) % segs
        bm_sh.faces.new((c0, rings[0][s], rings[0][sn])).material_index = 0
        bm_sh.faces.new((c1, rings[-1][sn], rings[-1][s])).material_index = 1 if s == 6 else 0

    ob_sh = finish_mesh_object("Step2_Clock_Pot_Shaft", bm_sh, [mat_shaft, mat_index], collection, smooth=False)
    ob_sh.location = Vector((x2, y_bush_end, z_axis))


# ---------------------------------------------------------------------------
# Full Circuit Assembly for Any Experiment 1 Mod-N Mode
# ---------------------------------------------------------------------------
MODES = {
    "exp1-mod16-binary": {
        "title": "Mod-16 Binary Counter (0-15)",
        "reset_wires": [
            ("Step6_Reset_R01_to_GND", (31, "b"), (30, "bot_minus"), "black", 0.0065, 0.0),
            ("Step6_Reset_R02_to_GND", (32, "b"), (33, "bot_minus"), "black", 0.0065, 0.0),
        ],
    },
    "exp1-mod10-bcd": {
        "title": "Mod-10 BCD Decade Counter (0-9)",
        "reset_wires": [
            ("Step6_Reset_R01_to_QB", (31, "c"), (35, "g"), "magenta", 0.0145, 0.0),
            ("Step6_Reset_R02_to_QD", (32, "c"), (33, "g"), "white",   0.0115, 0.0),
        ],
    },
    "exp1-mod6": {
        "title": "Mod-6 Counter (0-5)",
        "reset_wires": [
            ("Step6_Reset_R01_to_QB", (31, "c"), (35, "g"), "magenta", 0.0145, 0.0),
            ("Step6_Reset_R02_to_QC", (32, "c"), (36, "g"), "white",   0.0175, 0.0),
        ],
    },
    "exp1-mod8": {
        "title": "Mod-8 Counter (0-7)",
        "reset_wires": [
            ("Step6_Reset_R01_to_R02_Bridge", (31, "b"), (32, "b"), "magenta", 0.0042, 0.0),
            ("Step6_Reset_R02_to_QD",         (32, "c"), (33, "g"), "white",   0.0120, 0.0),
        ],
    },
    "exp1-mod12": {
        "title": "Mod-12 Counter (0-11)",
        "reset_wires": [
            ("Step6_Reset_R01_to_QC", (31, "c"), (36, "g"), "magenta", 0.0175, 0.0),
            ("Step6_Reset_R02_to_QD", (32, "c"), (33, "g"), "white",   0.0120, 0.0),
        ],
    },
}


def clear_scene() -> None:
    MAT_CACHE.clear()
    bpy.ops.wm.read_factory_settings(use_empty=True)


def build_circuit_scene(mode_id: str, power_mode: str = "mb102", clock_mode: str = "555") -> dict:
    clear_scene()
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0
    root_col = scene.collection

    # Step 0: MB-102 830-tie-point breadboard
    bb_tex = generate_breadboard_top_texture()
    build_breadboard(root_col, bb_tex)

    # Step 1: Power Supply Stage — either snap-on MB-102 power module OR LM7805 regulator
    if power_mode == "mb102":
        build_mb102_power_module(root_col)
    else:
        build_lm7805("Step1_Power_LM7805", col_in=3, row="e", collection=root_col)
        build_power_leads_9v(root_col)
        build_ceramic_cap("Step1_Power_Cap_In_0u1",  (3, "d"), (4, "d"), root_col)
        build_ceramic_cap("Step1_Power_Cap_Out_0u1", (4, "b"), (5, "b"), root_col)
        build_jumper_wire("Step1_Power_Wire_7805_GND",  (4, "a"), (4, "bot_minus"), "black", root_col, 0.0055)
        build_jumper_wire("Step1_Power_Wire_7805_5V",   (5, "a"), (5, "bot_plus"),  "red",   root_col, 0.0055)
        build_jumper_wire("Step1_Power_RailBridge_5V",  (9, "bot_plus"),  (9, "top_plus"),   "red",   root_col, 0.0110)
        build_jumper_wire("Step1_Power_RailBridge_GND", (10, "bot_minus"), (10, "top_minus"), "black", root_col, 0.0135)

    # Step 2: Clock Stage (Cols 15-24) — either NE555 1 Hz astable OR debounced Tactile Push-Button
    if clock_mode == "button":
        build_tactile_button(col_left=18, col_right=20, collection=root_col)
        build_resistor("Step2_Clock_R_Pullup_1k", (18, "top_plus"), (18, "i"), ("brown", "black", "red", "gold"), root_col)
        build_ceramic_cap("Step2_Clock_Cap_Debounce_0u1", (18, "h"), (20, "h"), root_col)
        build_jumper_wire("Step2_Clock_Wire_Btn_GND", (20, "a"), (20, "bot_minus"), "black", root_col, 0.0055)
        # Active-LOW Red Pulse LED: +5V (23+) -> Anode (23c) -> Cathode (22c) -> 330R (22b->18b) -> Switch Node (18)
        build_resistor("Step2_Clock_R_LED_330", (18, "b"), (22, "b"), ("orange", "orange", "brown", "gold"), root_col)
        build_led(
            "Step2_Clock_LED_CLK",
            (23, "c"),
            (22, "c"),
            dome_color=(0.90, 0.10, 0.10),
            emit_color=(1.0, 0.18, 0.12),
            default_on=False,
            collection=root_col,
        )
        build_jumper_wire("Step2_Clock_Wire_LED_5V", (23, "a"), (23, "bot_plus"), "red", root_col, 0.0055)
        build_jumper_wire("Step2_Clock_Wire_Btn_to_CKA", (18, "g"), (30, "g"), "cyan", root_col, 0.0145)
    else:
        build_dip_ic("Step2_Clock_IC_NE555", start_col=16, pin_count=8, label1="NE555P", label2="CLK", collection=root_col)
        build_ceramic_cap("Step2_Clock_Cap_Decouple_104", (15, "top_plus"), (15, "top_minus"), root_col)
        build_jumper_wire("Step2_Clock_Wire_Pin1_GND",   (16, "a"), (16, "bot_minus"), "black", root_col, 0.0055)
        build_jumper_wire("Step2_Clock_Wire_Pin4_5V",    (19, "a"), (20, "bot_plus"),  "red",   root_col, 0.0060)
        build_jumper_wire("Step2_Clock_Wire_Pin8_5V",    (16, "j"), (16, "top_plus"),  "red",   root_col, 0.0060)
        # R_A = 1 kOhm (Brn-Blk-Red-Gld), R_B_min = 1 kOhm in series with Rotary Potentiometer (variable R_B!)
        build_resistor("Step2_Clock_R_A_1k",     (17, "top_plus"), (17, "i"), ("brown", "black", "red", "gold"), root_col)
        build_resistor("Step2_Clock_R_Bmin_1k",  (17, "h"), (21, "h"), ("brown", "black", "red", "gold"), root_col)
        build_rotary_potentiometer(col_center=26, row="j", collection=root_col)
        build_jumper_wire("Step2_Clock_Wire_RB_to_Pot1",   (21, "g"), (24, "h"), "orange", root_col, 0.0062)
        build_jumper_wire("Step2_Clock_Wire_PotWiper_Node",(26, "h"), (22, "j"), "yellow", root_col, 0.0072)
        # 0.01 uF (103) Control Cap on Pin 5 -> GND
        build_ceramic_cap("Step2_Clock_Cap_Ctrl_103", (19, "i"), (20, "i"), root_col, color=(0.50, 0.19, 0.12))
        build_jumper_wire("Step2_Clock_Wire_Ctrl_GND",   (20, "j"), (20, "top_minus"), "black", root_col, 0.0052)
        # 10 uF Timing Electrolytic Cap on col 22 (+), col 23 (-) -> GND
        build_electrolytic_cap("Step2_Clock_Cap_Timing_10uF", (22, "i"), (23, "i"), root_col)
        build_jumper_wire("Step2_Clock_Wire_Timing_GND", (23, "j"), (23, "top_minus"), "black", root_col, 0.0052)
        # Timing Node (col 22) -> Pin 6 (18g) & across trench (22g -> 21d -> 17c Pin 2 TRIG)
        build_jumper_wire("Step2_Clock_Wire_Thresh_Node", (18, "g"), (22, "h"), "yellow", root_col, 0.0062)
        build_jumper_wire("Step2_Clock_Wire_Trench_Trig", (22, "g"), (21, "d"), "yellow", root_col, 0.0060)
        build_jumper_wire("Step2_Clock_Wire_Trig_Pin2",   (21, "c"), (17, "c"), "yellow", root_col, 0.0062)
        # Red Heartbeat LED + 330 Ohm (Orn-Orn-Brn-Gld)
        build_resistor("Step2_Clock_R_LED_330", (18, "b"), (22, "b"), ("orange", "orange", "brown", "gold"), root_col)
        build_led(
            "Step2_Clock_LED_CLK",
            (22, "c"),
            (23, "c"),
            dome_color=(0.90, 0.10, 0.10),
            emit_color=(1.0, 0.18, 0.12),
            default_on=True,
            collection=root_col,
        )
        build_jumper_wire("Step2_Clock_Wire_LED_GND", (23, "a"), (23, "bot_minus"), "black", root_col, 0.0055)
        # Clock Output wire from NE555 Pin 3 -> IC 7493 Pin 14 (CKA)
        build_jumper_wire("Step2_Clock_Wire_OUT_to_CKA", (18, "d"), (30, "g"), "cyan", root_col, 0.0155)

    # Step 3: IC 7493 Counter Stage (Cols 30-36) — Pin 5 = VCC, Pin 10 = GND!
    build_dip_ic("Step3_IC7493_Chip", start_col=30, pin_count=14, label1="SN74LS93N", label2="4BIT CTR", collection=root_col)
    build_jumper_wire("Step3_IC7493_Wire_Pin5_VCC",  (34, "a"), (34, "bot_plus"),  "red",   root_col, 0.0060)
    build_jumper_wire("Step3_IC7493_Wire_Pin10_GND", (34, "j"), (34, "top_minus"), "black", root_col, 0.0060)
    build_ceramic_cap("Step3_IC7493_Cap_Decouple_0u1", (35, "top_plus"), (35, "top_minus"), root_col)

    # Step 4: 4-Bit Binary LED Output Bar (QD MSB left -> QA LSB right: Cols 41, 46, 51, 56)
    led_specs = [
        ("QD", 41, (33, "i"), (41, "i"), "purple", 0.0110, -0.0016, False),
        ("QC", 46, (36, "h"), (46, "h"), "blue",   0.0085, -0.0012, True),
        ("QB", 51, (35, "i"), (51, "i"), "yellow", 0.0155,  0.0018, False),
        ("QA", 56, (32, "j"), (56, "j"), "green",  0.0195,  0.0016, True),
    ]
    for bit_name, col_led, src_hole, dst_hole, wire_col, arc_h, lat_y, def_on in led_specs:
        build_resistor(
            f"Step4_LEDBar_R_{bit_name}_330",
            (col_led, "g"),
            (col_led, "d"),
            ("orange", "orange", "brown", "gold"),
            root_col,
        )
        build_led(
            f"Step4_LEDBar_LED_{bit_name}",
            (col_led, "b"),
            (col_led + 1, "b"),
            dome_color=(0.10, 0.80, 0.28),
            emit_color=(0.18, 1.0, 0.36),
            default_on=def_on,
            collection=root_col,
        )
        build_jumper_wire(
            f"Step4_LEDBar_Wire_{bit_name}_GND",
            (col_led + 1, "a"),
            (col_led + 1, "bot_minus"),
            "black",
            root_col,
            0.0055,
        )
        build_jumper_wire(
            f"Step4_LEDBar_Wire_{bit_name}_Signal",
            src_hole,
            dst_hole,
            wire_col,
            root_col,
            arc_h,
            lateral_offset_y=lat_y,
        )

    # Step 5: QA (Pin 12) -> CKB (Pin 1) Cascade Jumper (forms 4-bit counter!)
    build_jumper_wire("Step5_Cascade_QA_to_CKB", (32, "g"), (30, "d"), "orange", root_col, 0.0115)

    # Step 6: Mode-specific Reset Jumpers on R0(1) Pin 2 (col 31) & R0(2) Pin 3 (col 32)
    for w_name, ha, hb, col_name, arc_h, lat in MODES[mode_id]["reset_wires"]:
        build_jumper_wire(w_name, ha, hb, col_name, root_col, arc_h, lat)

    # Export GLB
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    p_suf = "-mb102" if power_mode == "mb102" else ""
    c_suf = "-btn" if clock_mode == "button" else ""
    out_stem = f"{mode_id}{p_suf}{c_suf}"
    glb_path = ASSETS_DIR / f"{out_stem}.glb"
    bpy.ops.export_scene.gltf(
        filepath=str(glb_path),
        export_format="GLB",
        export_yup=True,
        export_apply=True,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
    )

    # Save .blend for Mod-10 BCD (for Blender Asset QA across variants)
    if mode_id == "exp1-mod10-bcd":
        BLEND_DIR.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_DIR / f"{out_stem}.blend"))

    mesh_objs = [o for o in scene.objects if o.type == "MESH"]
    total_tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in mesh_objs)
    return {
        "mode": out_stem,
        "objects": len(mesh_objs),
        "materials": len(bpy.data.materials),
        "tris": total_tris,
        "glb_kb": round(glb_path.stat().st_size / 1024.0, 1),
    }


def main() -> None:
    results = []
    for power_mode in ("mb102", "lm7805"):
        for clock_mode in ("555", "button"):
            for mode_id in MODES:
                results.append(build_circuit_scene(mode_id, power_mode=power_mode, clock_mode=clock_mode))
    print("BUILD_SUMMARY_JSON:", json.dumps(results))


if __name__ == "__main__":
    main()
