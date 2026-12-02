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
WIDTH, LENGTH, HEIGHT = 36.0, 140.0, 30.4
FLOOR, SPLIT, BEVEL = 3.2, 28.0, 3.0
CAVITY_WIDTH, CAVITY_START, CAVITY_END = 30.0, 3.0, 116.0
PICO_WIDTH, PICO_LENGTH, PICO_START = 21.0, 51.0, 4.0
PICO_SEAT = 6.5  # Illustrative PCB height above floor; use removable spacers.
IMU_WIDTH, IMU_LENGTH, IMU_START = 18.0, 25.0, 78.0
USB_WIDTH = 18.0  # Cable overmould access, open to the top of the tray.
TAB_WIDTH, TAB_LENGTH, TAB_HEIGHT = 22.0, 24.0, 12.0
JOINT_HOLES, JOINT_DIAMETER = (147.0, 157.0), 4.4
LIP_CLEARANCE, LIP_WALL, LIP_DEPTH = 0.3, 1.2, 1.2
BED = 192.0


def box(x0, x1, y0, y1, z0, z1):
    return (cq.Workplane("XY").box(x1-x0, y1-y0, z1-z0, centered=False)
            .translate((x0, y0, z0)))


def ring(x, y0, y1, z0, z1, wall):
    return box(-x, x, y0, y1, z0, z1).cut(
        box(-x+wall, x-wall, y0+wall, y1-wall, z0-1, z1+1))


def build():
    w, h, b = WIDTH/2, HEIGHT, BEVEL
    section = [(-w+b, 0), (w-b, 0), (w, b), (w, h-b),
               (w-b, h), (-w+b, h), (-w, h-b), (-w, b)]
    outer = cq.Workplane("XZ").polyline(section).close().extrude(-LENGTH)
    outline = [(-13, 0), (13, 0), (18, 5), (18, 120),
               (13, LENGTH), (-13, LENGTH), (-18, 120), (-18, 5)]
    outer = outer.intersect(cq.Workplane("XY").polyline(outline).close().extrude(h))
    tray = outer.intersect(box(-50, 50, -1, LENGTH+1, 0, SPLIT))
    tray = tray.cut(box(-CAVITY_WIDTH/2, CAVITY_WIDTH/2,
                        CAVITY_START, CAVITY_END, FLOOR, HEIGHT+1))
    tray = tray.cut(box(-USB_WIDTH/2, USB_WIDTH/2, -1, 9, FLOOR, HEIGHT+1))
    # Keep the floor universal: removable insulating spacers let the board sit
    # higher when Dupont housings are below it. Ties/tape provide retention.
    # Paired strap slots outside board footprints; bottom recess hides a tie.
    for y in (28.0, 46.0, 90.0):
        for x in (-12.5, 12.5):
            tray = tray.cut(box(x-1, x+1, y-2, y+2, -1, FLOOR+0.1))
        tray = tray.cut(box(-13.5, 13.5, y-2, y+2, -1, 1.0))
    tab = box(-TAB_WIDTH/2, TAB_WIDTH/2, LENGTH-1, LENGTH+TAB_LENGTH, 0, TAB_HEIGHT)
    tray = tray.union(tab)
    for y in JOINT_HOLES:
        hole = cq.Workplane("XY").center(0, y).circle(JOINT_DIAMETER/2).extrude(TAB_HEIGHT+1)
        tray = tray.cut(hole)
    lid = outer.intersect(box(-50, 50, -1, LENGTH+1, SPLIT, HEIGHT))
    # Broad open-ended window covers approximate BOOTSEL position, not a tiny
    # hole requiring a precisely measured switch centre.
    lid = lid.cut(box(-10, 10, -1, 22, SPLIT-1, HEIGHT+1))
    lip = ring(CAVITY_WIDTH/2-LIP_CLEARANCE, 24, 114,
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
    # Design envelopes, not claims about the user's assembled boards.
    envelopes = {
        "Pico PCB + upper wiring allowance": box(-PICO_WIDTH/2, PICO_WIDTH/2,
            PICO_START, PICO_START+PICO_LENGTH, FLOOR+PICO_SEAT, 26.7),
        "Pico downward header, left": box(-9.8, -8.0, 6, 54, 3.7, 9.69),
        "Pico downward header, right": box(8.0, 9.8, 6, 54, 3.7, 9.69),
        "Alternative Pico, lower wiring": box(-12, 12, 5, 56, 3.7, 19.2),
        "Alternative Pico, raised PCB and components": box(-10.5, 10.5, 4, 55, 19.2, 24.7),
        "IMU + wiring allowance": box(-IMU_WIDTH/2, IMU_WIDTH/2,
            IMU_START, IMU_START+IMU_LENGTH, 4.2, 25.2),
        "USB insertion corridor": box(-8, 8, -20, 4, 8, 20),
        "BOOTSEL access": box(-9, 9, 10, 20, 11, 40),
    }
    for name, envelope in envelopes.items():
        for part in (tray, lid):
            assert part.intersect(envelope).val().Volume() < 1e-6, name
    print("BREP, single-solid, print-bed, assembly and design-envelope checks passed.")


def preview(tray, lid):
    fig = plt.figure(figsize=(13, 8), facecolor="#f1f4f3")
    ax = fig.add_subplot(121, projection="3d")
    ax.set_facecolor("#f1f4f3")
    for shape, color, alpha in ((tray, "#198b84", 1),
                                (lid.translate((49, 0, -20)), "#657c8b", 1)):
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
    ax.set(xlim=(-24, 72), ylim=(-8, 170), zlim=(0, 36))
    ax.set_box_aspect((96, 178, 50))
    ax.view_init(elev=52, azim=-62)
    ax.set_axis_off()
    ax.set_title("PRINTED PARTS / COVER REMOVED", fontsize=11, loc="left", color="#194842")
    ax2 = fig.add_subplot(122)
    ax2.set_facecolor("#f1f4f3")
    from matplotlib.patches import Rectangle, Polygon
    ax2.add_patch(Polygon([(-13, 0), (13, 0), (18, 5), (18, 120), (13, 140),
                          (11, 140), (11, 164), (-11, 164), (-11, 140),
                          (-13, 140), (-18, 120), (-18, 5)], facecolor="#198b84"))
    ax2.add_patch(Rectangle((-15, 3), 30, 113, facecolor="#d9e9e4"))
    ax2.add_patch(Rectangle((-9, 0), 18, 5, facecolor="#f1f4f3"))
    for x, y, w, length, color in ((-10.5, 4, 21, 51, "#7aa66b"),
                                  (-9, 78, 18, 25, "#668dac")):
        ax2.add_patch(Rectangle((x, y), w, length, facecolor=color, edgecolor="white"))
    for y in JOINT_HOLES:
        ax2.add_patch(plt.Circle((0, y), JOINT_DIAMETER/2, color="#f1f4f3"))
    for xy, textxy, label in [((0, 154), (29, 151), "Future head joint\n22 × 24 × 12 mm tab\nTwo Ø4.4 mm holes"),
                              ((0, 91), (29, 95), "MPU envelope\n25 × 18 mm"),
                              ((0, 65), (29, 68), "23 mm between boards\nWire routing / slack"),
                              ((0, 35), (29, 40), "Pico 2 envelope\n51 × 21 mm"),
                              ((0, 14), (29, 15), "BOOTSEL window above\nUSB exits the butt ↓")]:
        ax2.annotate(label, xy=xy, xytext=textxy, fontsize=9, color="#194842",
                     arrowprops={"arrowstyle":"-", "color":"#66827a"}, va="center")
    ax2.annotate("", xy=(-25, 0), xytext=(-25, 164), arrowprops={"arrowstyle":"<->", "color":"#194842"})
    ax2.text(-29, 82, "164 mm overall", rotation=90, ha="center", va="center", color="#194842")
    ax2.set(xlim=(-35, 108), ylim=(-8, 173), aspect="equal")
    ax2.set_axis_off()
    ax2.set_title("COMPONENT LAYOUT / TOP VIEW", fontsize=11, loc="left", color="#194842")
    fig.suptitle("PICOL / ball — handle fit prototype", fontsize=22, color="#153d3c", x=0.06, ha="left")
    fig.text(0.06, 0.90, "36 mm wide · 30.4 mm assembled · open USB + BOOTSEL · removable cover", color="#48655e", fontsize=11)
    fig.text(0.06, 0.04, "Nominal CAD only. Header/wire envelopes, retention and future head joint require a physical fit check.", color="#48655e", fontsize=10)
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
    restored = cq.importers.importStep(str(OUT / "handle.step"))
    assert len(restored.solids().vals()) == 2
    assert abs(sum(s.Volume() for s in restored.solids().vals()) -
               tray.val().Volume() - lid.val().Volume()) < 1e-4
    print("STEP round-trip preserves both solids and their volume.")
    preview(tray, lid)


if __name__ == "__main__":
    main()
