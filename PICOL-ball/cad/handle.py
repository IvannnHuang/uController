# /// script
# requires-python = ">=3.11,<3.13"
# dependencies = ["cadquery==2.8.0", "trimesh==5.2.2", "matplotlib==3.11.0"]
# ///
"""Parametric PICOL-ball fit prototype, millimetres. Run: uv run handle.py.

Overwrites the current STL, STEP and preview; no versioned output folders.
CAD frame only: X across grip, Y butt -> head, Z floor -> removable lid.
This frame does not change the firmware or accepted sensor-axis mapping.
"""
from pathlib import Path
import cadquery as cq
import numpy as np
import trimesh
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

OUT = Path(__file__).resolve().parent
WIDTH, LENGTH, HEIGHT = 36.0*1.2, 140.0*(2/3), 30.4
WALL, FLOOR, COVER = 3.0*0.75, 3.2*0.75, 2.4*0.75
SPLIT, BEVEL = HEIGHT-COVER, 3.0*0.75
CAVITY_WIDTH, CAVITY_START, CAVITY_END = WIDTH-2*WALL, WALL, LENGTH-24
BUTT_CLIP, NECK_HALF_WIDTH, NECK_TAPER = 5.0, 13.0, 20.0
# Parallel offset of the outer 45-degree butt corners maintains wall thickness.
CAVITY_CLIP = BUTT_CLIP-WALL*(2-np.sqrt(2))
RECT_START = CAVITY_START+CAVITY_CLIP
BREADBOARD_WIDTH, BREADBOARD_LENGTH, BREADBOARD_HEIGHT = 36.0, 46.0, 10.0
PICO_WIDTH, PICO_LENGTH, PICO_START = 21.0, 51.0, 4.0
# Approximate USB-end overhang from the user's "three pin headers" description.
OVERHANG = 3*2.54
BREADBOARD_START = PICO_START+OVERHANG
USB_WIDTH = 18.0  # Cable overmould access, open to the top of the tray.
TAB_WIDTH, TAB_LENGTH, TAB_HEIGHT = 22.0, 24.0, 12.0
JOINT_HOLES, JOINT_DIAMETER = (LENGTH+7, LENGTH+17), 4.4
LIP_CLEARANCE, LIP_WALL, LIP_DEPTH = 0.3, 1.2, 1.2
STRAP_Y = (20.0, 42.0, 62.0)
STRAP_X = CAVITY_WIDTH/2-2.0
BED = 192.0


def box(x0, x1, y0, y1, z0, z1):
    return (cq.Workplane("XY").box(x1-x0, y1-y0, z1-z0, centered=False)
            .translate((x0, y0, z0)))


def ring(x, y0, y1, z0, z1, wall):
    return box(-x, x, y0, y1, z0, z1).cut(
        box(-x+wall, x-wall, y0+wall, y1-wall, z0-1, z1+1))


def outline():
    w = WIDTH/2
    return [(-w+BUTT_CLIP, 0), (w-BUTT_CLIP, 0), (w, BUTT_CLIP),
            (w, LENGTH-NECK_TAPER), (NECK_HALF_WIDTH, LENGTH),
            (-NECK_HALF_WIDTH, LENGTH), (-w, LENGTH-NECK_TAPER), (-w, BUTT_CLIP)]


def pocket_outline():
    x = CAVITY_WIDTH/2
    return [(-x+CAVITY_CLIP, CAVITY_START), (x-CAVITY_CLIP, CAVITY_START),
            (x, RECT_START), (x, CAVITY_END), (-x, CAVITY_END), (-x, RECT_START)]


def outer_body():
    """Full-height beveled grip, before the tray/cover split and cavity."""
    w, h, b = WIDTH/2, HEIGHT, BEVEL
    section = [(-w+b, 0), (w-b, 0), (w, b), (w, h-b),
               (w-b, h), (-w+b, h), (-w, h-b), (-w, b)]
    outer = cq.Workplane("XZ").polyline(section).close().extrude(-LENGTH)
    return outer.intersect(cq.Workplane("XY").polyline(outline()).close().extrude(h))


def cavity():
    """Electronics pocket plus the USB cable opening through the butt wall."""
    pocket = (cq.Workplane("XY").polyline(pocket_outline()).close()
              .extrude(HEIGHT+1).translate((0, 0, FLOOR)))
    return pocket.union(box(-USB_WIDTH/2, USB_WIDTH/2, -1, 9, FLOOR, HEIGHT+1))


def build():
    outer = outer_body()
    tray = outer.intersect(box(-50, 50, -1, LENGTH+1, 0, SPLIT))
    tray = tray.cut(cavity())
    # Keep the floor universal: removable insulating spacers let the board sit
    # higher when Dupont housings are below it. Ties/tape provide retention.
    # Slots near the cavity edges allow ties around a compact breadboard.
    for y in STRAP_Y:
        for x in (-STRAP_X, STRAP_X):
            tray = tray.cut(box(x-1, x+1, y-2, y+2, -1, FLOOR+0.1))
        tray = tray.cut(box(-STRAP_X-1, STRAP_X+1, y-2, y+2, -1, 1.0))
    tab = box(-TAB_WIDTH/2, TAB_WIDTH/2, LENGTH-1, LENGTH+TAB_LENGTH, 0, TAB_HEIGHT)
    tray = tray.union(tab)
    for y in JOINT_HOLES:
        hole = cq.Workplane("XY").center(0, y).circle(JOINT_DIAMETER/2).extrude(TAB_HEIGHT+1)
        tray = tray.cut(hole)
    lid = outer.intersect(box(-50, 50, -1, LENGTH+1, SPLIT, HEIGHT))
    # Broad open-ended window covers approximate BOOTSEL position, not a tiny
    # hole requiring a precisely measured switch centre.
    lid = lid.cut(box(-10, 10, -1, 22, SPLIT-1, HEIGHT+1))
    lip = ring(CAVITY_WIDTH/2-LIP_CLEARANCE, 24, CAVITY_END-2,
               SPLIT-LIP_DEPTH, SPLIT+0.1, LIP_WALL)
    lid = lid.union(lip)
    # Print the cover outer face down, alignment lip up, with its lowest Z=0.
    lid_print = lid.rotate((0, 0, 0), (1, 0, 0), 180).translate((0, LENGTH, HEIGHT))
    return tray, lid, lid_print


def validate(tray, lid, lid_print):
    for name, shape in (("tray", tray), ("lid", lid_print)):
        assert shape.val().isValid(), f"Invalid BREP: {name}"
        assert len(shape.solids().vals()) == 1, f"Disconnected {name}"
        bounds = shape.val().BoundingBox()
        dims = (bounds.xlen, bounds.ylen, bounds.zlen)
        assert max(dims) < BED and abs(bounds.zmin) < 1e-6
        print(f"{name}: {dims[0]:.1f} x {dims[1]:.1f} x {dims[2]:.1f} mm; "
              f"solid volume {shape.val().Volume()/1000:.1f} cm^3")
    assert tray.intersect(lid).val().Volume() < 1e-6, "Lid collision"
    # Clearance gauges, not a measured breadboard or component arrangement.
    # Keep 0.5 mm margin around the rectangular footprint and above the floor.
    envelopes = {
        "Rectangular breadboard clearance gauge": box(-CAVITY_WIDTH/2+0.5,
            CAVITY_WIDTH/2-0.5, RECT_START+0.5, CAVITY_END-0.5,
            FLOOR+0.5, SPLIT-LIP_DEPTH-0.1),
        "User breadboard with 0.5 mm mounting allowance": box(-BREADBOARD_WIDTH/2,
            BREADBOARD_WIDTH/2, BREADBOARD_START, BREADBOARD_START+BREADBOARD_LENGTH,
            FLOOR+0.5, FLOOR+0.5+BREADBOARD_HEIGHT),
        "Illustrative overhanging Pico clearance": box(-PICO_WIDTH/2, PICO_WIDTH/2,
            PICO_START, PICO_START+PICO_LENGTH, FLOOR+0.5+BREADBOARD_HEIGHT, 26.7),
        "USB insertion corridor": box(-8, 8, -20, 4, 8, 26.7),
        "BOOTSEL access": box(-9, 9, 10, 20, 11, 40),
    }
    for name, envelope in envelopes.items():
        for part in (tray, lid):
            assert part.intersect(envelope).val().Volume() < 1e-6, name
    assert abs(WIDTH/36-1.2) < 1e-9 and abs(LENGTH/140-2/3) < 1e-9
    assert abs(WALL/3-0.75) < 1e-9
    print(f"Cavity: {CAVITY_WIDTH:.2f} mm wide, {CAVITY_END-RECT_START:.2f} mm "
          f"straight length, {SPLIT-FLOOR:.2f} mm deep ({SPLIT-LIP_DEPTH-FLOOR:.2f} below lip).")
    print(f"Breadboard side clearance: {(CAVITY_WIDTH-BREADBOARD_WIDTH)/2:.2f} mm; "
          "full populated assembly height/layout remains unmeasured.")
    print("BREP, single-solid, print-bed, assembly and clearance-gauge checks passed.")


def preview(tray, lid):
    fig = plt.figure(figsize=(13, 8), facecolor="#f1f4f3")
    ax = fig.add_subplot(121, projection="3d")
    ax.set_facecolor("#f1f4f3")
    for shape, color, alpha in ((tray, "#198b84", 1),
                                (lid.translate((WIDTH+12, 0, -20)), "#657c8b", 1)):
        vertices, faces = shape.val().tessellate(0.15)
        vertices = np.array([v.toTuple() for v in vertices])
        triangles = vertices[np.array(faces)]
        # Cull back faces so hidden undersides do not obscure the cavity in
        # Matplotlib's painter-style renderer. Camera matches view_init below.
        elev, azim = np.deg2rad((52, -62))
        toward_camera = np.array([np.cos(elev)*np.cos(azim),
                                  np.cos(elev)*np.sin(azim), np.sin(elev)])
        normals = np.cross(triangles[:, 1]-triangles[:, 0], triangles[:, 2]-triangles[:, 0])
        triangles = triangles[normals @ toward_camera > 1e-8]
        ax.add_collection3d(Poly3DCollection(triangles,
                           facecolors=color, linewidths=0, shade=True, alpha=alpha))
    ax.set(xlim=(-WIDTH/2-5, 1.5*WIDTH+17), ylim=(-8, LENGTH+TAB_LENGTH+6), zlim=(0, 36))
    ax.set_box_aspect((2*WIDTH+22, LENGTH+TAB_LENGTH+14, 45))
    ax.view_init(elev=52, azim=-62)
    ax.set_axis_off()
    ax.set_title("PRINTED PARTS / COVER REMOVED", fontsize=11, loc="left", color="#194842")
    ax2 = fig.add_subplot(122)
    ax2.set_facecolor("#f1f4f3")
    from matplotlib.patches import Rectangle, Polygon
    ax2.add_patch(Polygon(outline(), facecolor="#198b84"))
    ax2.add_patch(Rectangle((-TAB_WIDTH/2, LENGTH), TAB_WIDTH, TAB_LENGTH, facecolor="#198b84"))
    ax2.add_patch(Polygon(pocket_outline(), facecolor="#d9e9e4"))
    ax2.add_patch(Rectangle((-USB_WIDTH/2, 0), USB_WIDTH, 9, facecolor="#d9e9e4"))
    ax2.add_patch(Rectangle((-CAVITY_WIDTH/2+0.5, RECT_START+0.5),
                 CAVITY_WIDTH-1, CAVITY_END-RECT_START-1,
                 facecolor="none", edgecolor="#b87727", linestyle="--", linewidth=1.5))
    ax2.add_patch(Rectangle((-BREADBOARD_WIDTH/2, BREADBOARD_START),
                 BREADBOARD_WIDTH, BREADBOARD_LENGTH, facecolor="#c3c9cb", edgecolor="white"))
    ax2.add_patch(Rectangle((-PICO_WIDTH/2, PICO_START), PICO_WIDTH, PICO_LENGTH,
                 facecolor="#7aa66b", edgecolor="white"))
    for y in JOINT_HOLES:
        ax2.add_patch(plt.Circle((0, y), JOINT_DIAMETER/2, color="#f1f4f3"))
    for y in STRAP_Y:
        for x in (-STRAP_X, STRAP_X):
            ax2.add_patch(Rectangle((x-1, y-2), 2, 4, facecolor="#f1f4f3"))
    for xy, textxy, label in [((0, LENGTH+12), (31, LENGTH+12), "Future head joint\n22 × 24 × 12 mm tab\nTwo Ø4.4 mm holes"),
                              ((0, 56), (31, 65), f"Compact assembly cavity\n{CAVITY_WIDTH:.1f} mm wide × {CAVITY_END-RECT_START:.1f} mm straight\n{SPLIT-LIP_DEPTH-FLOOR:.1f} mm high below cover lip"),
                              ((0, 35), (31, 38), "Breadboard: 46 × 36 × 10 mm\nPico overhang ≈7.6 mm\nTotal wired height unmeasured"),
                              ((0, 12), (31, 12), "BOOTSEL window above\nUSB exits the butt ↓")]:
        ax2.annotate(label, xy=xy, xytext=textxy, fontsize=9, color="#194842",
                     arrowprops={"arrowstyle":"-", "color":"#66827a"}, va="center")
    dim_x = -WIDTH/2-7
    ax2.annotate("", xy=(dim_x, 0), xytext=(dim_x, LENGTH+TAB_LENGTH),
                 arrowprops={"arrowstyle":"<->", "color":"#194842"})
    ax2.text(dim_x-4, (LENGTH+TAB_LENGTH)/2, f"{LENGTH+TAB_LENGTH:.1f} mm overall",
             rotation=90, ha="center", va="center", color="#194842")
    ax2.set(xlim=(dim_x-10, 116), ylim=(-8, LENGTH+TAB_LENGTH+8), aspect="equal")
    ax2.set_axis_off()
    ax2.set_title("BREADBOARD CAVITY / TOP VIEW", fontsize=11, loc="left", color="#194842")
    fig.suptitle("PICOL / ball — compact handle", fontsize=22, color="#153d3c", x=0.06, ha="left")
    fig.text(0.06, 0.90, f"{WIDTH:.1f} mm wide · {LENGTH:.1f} mm grip length · {WALL:.2f} mm walls · {HEIGHT:.1f} mm assembled height", color="#48655e", fontsize=11)
    fig.text(0.06, 0.04, "Nominal CAD. Breadboard size supplied by user; Pico placement is illustrative. MPU/wiring layout still needs checking.", color="#48655e", fontsize=10)
    fig.subplots_adjust(left=0.04, right=0.99, top=0.84, bottom=0.10, wspace=0.02)
    fig.savefig(OUT / "handle_preview.png", dpi=160)
    plt.close(fig)


def main():
    tray, lid, lid_print = build()
    validate(tray, lid, lid_print)
    for name, shape in (("handle_tray", tray), ("handle_cover", lid_print)):
        path = OUT / f"{name}.stl"
        cq.exporters.export(shape, str(path), tolerance=0.05, angularTolerance=0.1)
        mesh = trimesh.load_mesh(path)
        assert mesh.is_watertight and mesh.is_winding_consistent and mesh.volume > 0
        assert len(mesh.split()) == 1
        assert max(mesh.extents) < BED
        print(f"{path.name}: closed, consistently oriented mesh; {len(mesh.faces)} triangles")
    assembly = cq.Assembly(name="PICOL_handle")
    assembly.add(tray, name="tray", color=cq.Color(0.1, 0.55, 0.52))
    assembly.add(lid, name="cover", color=cq.Color(0.40, 0.49, 0.55))
    assembly.export(str(OUT / "handle.step"))
    step = OUT / "handle.step"
    step.write_text("\n".join(line.rstrip() for line in step.read_text().splitlines())+"\n")
    restored = cq.importers.importStep(str(step))
    assert len(restored.solids().vals()) == 2
    assert abs(sum(s.Volume() for s in restored.solids().vals()) -
               tray.val().Volume() - lid.val().Volume()) < 1e-4
    print("STEP round-trip preserves both solids and their volume.")
    preview(tray, lid)


if __name__ == "__main__":
    main()
