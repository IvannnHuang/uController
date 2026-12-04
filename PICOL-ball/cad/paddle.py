# /// script
# requires-python = ">=3.11,<3.13"
# dependencies = ["cadquery==2.8.0", "trimesh==5.2.2", "matplotlib==3.11.0"]
# ///
"""One-piece PICOL-ball paddle with a hinged lid, millimetres.

The compact handle tray is kept and an open honeycomb head replaces the bolt
tab. A lid covers the handle top and swings open about two pegs that sit in
holes through the side walls near the head end. Slits free a springy arm on
each side so the pegs can be squeezed in once at assembly. The lid's head end
is rounded about the hinge axis so it clears the raised nose while opening;
the nose stops it at about 90 degrees. There is no latch.

Run from the repository root: uv run PICOL-ball/cad/paddle.py
Overwrites paddle.stl, paddle_lid.stl, paddle.step and paddle_preview.png.
Handle CAD frame: X across grip, Y butt -> head, Z floor -> lid. paddle.stl is
rotated about Z to fit the bed; the STEP keeps the CAD frame.
Nominal CAD only: fit, hinge feel and strength still need physical checks.
"""
from pathlib import Path
import cadquery as cq
import numpy as np
import trimesh
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
from handle import (box, outer_body, build as build_handle, LENGTH, WIDTH, HEIGHT,
                    FLOOR, SPLIT, CAVITY_WIDTH, CAVITY_END, NECK_HALF_WIDTH, BED,
                    BREADBOARD_WIDTH, BREADBOARD_LENGTH, BREADBOARD_HEIGHT,
                    BREADBOARD_START, PICO_WIDTH, PICO_LENGTH, PICO_START)

OUT = Path(__file__).resolve().parent

# Hinged lid. A = inner face of each side wall. The hinge axis runs along X
# through both pegs. Lid points within HINGE_R of the axis may lie on its head
# side; everything else lies on the butt side, so the lid can swing open.
A = CAVITY_WIDTH/2
CLEAR = 0.3                          # running clearance
SKIRT_T, PEG_D, HOLE_D, PEG_TIP = 1.6, 4.0, 4.4, 0.5
PEG_Z = 25.0                         # 1.4 mm of wall stays above each hole
HINGE_R = HEIGHT-PEG_Z               # lid top surface radius about the axis
PEG_Y = CAVITY_END-HINGE_R-CLEAR     # open lid clears the nose by CLEAR
SKIRT_BOTTOM, SKIRT_START = PEG_Z-3.0, PEG_Y-6.0
PEG_OUT = WIDTH/2-0.3                # peg tip just inside the outer wall face
SKIRT_OUT = A-CLEAR
# Lid strips over the wall tops must stay this far behind the axis, or they
# would swing down into the walls.
OVER_WALL_END = PEG_Y-(SPLIT-PEG_Z)-CLEAR
# Assembly arms: slits free X=ARM_INNER..edge from ARM_ROOT to the hinge end.
ARM_INNER, SLIT, ARM_LENGTH = 17.0, 2.5, 40.0
ARM_ROOT = PEG_Y-ARM_LENGTH
RELEASE = PEG_OUT-A+CLEAR            # squeeze needed for a peg tip to clear

# Head lies on the bed in the tray floor plane, so it prints flat without
# support. Its mid-plane is therefore below the grip centre.
THICKNESS = 12.0
FACE_WIDTH, FACE_LENGTH, NECK_EXPOSED = 100.0, 105.0, 10.0
FACE_Y0 = LENGTH+NECK_EXPOSED
FACE_Y1 = FACE_Y0+FACE_LENGTH
TOP_RADIUS, BOTTOM_RADIUS, BORDER, NECK_FILLET = 35.0, 20.0, 4.0, 5.0
NECK_HALF = NECK_HALF_WIDTH          # flush with the handle end face
THROAT = [(-NECK_HALF, LENGTH-1), (NECK_HALF, LENGTH-1), (NECK_HALF, FACE_Y0+2),
          (24.0, FACE_Y0+12), (-24.0, FACE_Y0+12), (-NECK_HALF, FACE_Y0+2)]
GUSSET_HEIGHT, GUSSET_LENGTH = 20.0, 16.0

# Honeycomb: explicit through-openings, no face skins. 1.2 mm ribs are three
# 0.4 mm nozzle lines. Clipped edge cells below the fraction stay solid.
CELL, RIB = 6.0, 1.2
PITCH = CELL+RIB
MIN_CELL_FRACTION = 0.45
CELL_AREA = np.sqrt(3)/2*CELL**2

BRIM, PLA_DENSITY = 5.0, 1.24


def prism(points, z0=0.0, z1=THICKNESS):
    return (cq.Workplane("XY").polyline(points).close()
            .extrude(z1-z0).translate((0, 0, z0)))


def rounded_rect(width, y0, y1, r_bottom, r_top, z0, z1):
    shape = box(-width/2, width/2, y0, y1, z0, z1)
    shape = shape.edges("|Z and >Y").fillet(r_top)
    return shape.edges("|Z and <Y").fillet(r_bottom)


def x_rod(radius, y, z, x0, x1):
    """Cylinder along X from x0 to x1 (either order)."""
    return (cq.Workplane("YZ", origin=(min(x0, x1), 0, 0)).center(y, z)
            .circle(radius).extrude(abs(x1-x0)))


def build_tray(original):
    """Original tray, bolt tab removed, nose raised flush with the closed lid,
    and a hinge hole through each side wall."""
    tray = original.cut(box(-50, 50, LENGTH, LENGTH+60, -1, HEIGHT+1))
    tray = tray.union(outer_body().intersect(box(-50, 50, CAVITY_END, LENGTH,
                                                 SPLIT-0.01, HEIGHT)))
    for side in (-1, 1):
        tray = tray.cut(x_rod(HOLE_D/2, PEG_Y, PEG_Z, side*(A-0.5), side*(WIDTH/2+1)))
    return tray


def arm_parts(side):
    """One arm's skirt and hinge peg."""
    x_skirt = sorted((side*(SKIRT_OUT-SKIRT_T), side*SKIRT_OUT))
    skirt = box(*x_skirt, SKIRT_START, PEG_Y+HINGE_R, SKIRT_BOTTOM, SPLIT+0.01)
    peg = x_rod(PEG_D/2, PEG_Y, PEG_Z, side*(SKIRT_OUT-0.5), side*PEG_OUT)
    peg = peg.faces(">X" if side > 0 else "<X").chamfer(PEG_TIP)
    return skirt.union(peg)


def arm_strip(side):
    return box(*sorted((side*ARM_INNER, side*30)), ARM_ROOT, LENGTH+1, 0, HEIGHT+1)


def swing_envelope():
    """Space a closed lid may occupy and still swing open."""
    return box(-50, 50, -5, PEG_Y, 0, 40).union(x_rod(HINGE_R, PEG_Y, PEG_Z, -30, 30))


def build_lid(squeeze=0.0):
    """Closed lid. squeeze>0 moves both arms inward rigidly, approximating the
    squeezed assembly state for clearance checks only."""
    cap = outer_body().intersect(box(-50, 50, -1, LENGTH+1, SPLIT, HEIGHT))
    for side in (-1, 1):
        cap = cap.cut(box(*sorted((side*(ARM_INNER-SLIT), side*ARM_INNER)),
                          ARM_ROOT, LENGTH+1, SPLIT-1, HEIGHT+1))
        cap = cap.cut(box(*sorted((side*SKIRT_OUT, side*30)), OVER_WALL_END,
                          LENGTH+1, SPLIT-0.01, HEIGHT+1))
    envelope = swing_envelope()
    if not squeeze:
        return cap.union(arm_parts(-1)).union(arm_parts(1)).intersect(envelope)
    parts = [cap.cut(arm_strip(-1)).cut(arm_strip(1)).intersect(envelope).val()]
    for side in (-1, 1):
        arm = cap.intersect(arm_strip(side)).union(arm_parts(side)).intersect(envelope)
        parts.append(arm.translate((-side*squeeze, 0, 0)).val())
    return cq.Workplane("XY").add(cq.Compound.makeCompound(parts))


def swing(lid, degrees):
    """Positive opens: the butt end rises about the hinge axis."""
    return lid.rotate((0, PEG_Y, PEG_Z), (1, PEG_Y, PEG_Z), -degrees)


def cell_centres():
    dx = PITCH*np.sqrt(3)/2
    columns = int(FACE_WIDTH/2/dx)+2
    rows = np.arange(FACE_Y0-PITCH, FACE_Y1+PITCH, PITCH)
    return [(i*dx, y+(PITCH/2 if i % 2 else 0))
            for i in range(-columns, columns+1) for y in rows]


def build_head():
    face = rounded_rect(FACE_WIDTH, FACE_Y0, FACE_Y1, BOTTOM_RADIUS, TOP_RADIUS,
                        0, THICKNESS)
    head = face.union(prism(THROAT))
    for x in (-NECK_HALF, NECK_HALF):
        corner = cq.selectors.BoxSelector((x-0.5, FACE_Y0-0.5, -1),
                                          (x+0.5, FACE_Y0+0.5, THICKNESS+1))
        head = head.edges(corner).fillet(NECK_FILLET)
    gusset = (cq.Workplane("YZ").polyline([
        (LENGTH-1, 0), (LENGTH-1, GUSSET_HEIGHT),
        (LENGTH+GUSSET_LENGTH, THICKNESS), (LENGTH+GUSSET_LENGTH, 0)]).close()
        .extrude(NECK_HALF, both=True))
    head = head.union(gusset)

    inner = rounded_rect(FACE_WIDTH-2*BORDER, FACE_Y0+BORDER, FACE_Y1-BORDER,
                         BOTTOM_RADIUS-BORDER, TOP_RADIUS-BORDER, -1, THICKNESS+1)
    region = inner.cut(prism(THROAT, -2, THICKNESS+2))
    cells = (cq.Workplane("XY").pushPoints(cell_centres())
             .polygon(6, 2*CELL/np.sqrt(3)).extrude(THICKNESS+2).translate((0, 0, -1)))
    clipped = cells.intersect(region).solids().vals()
    openings = [s for s in clipped
                if s.Volume() >= MIN_CELL_FRACTION*CELL_AREA*(THICKNESS+2)]
    head = head.cut(cq.Compound.makeCompound(openings))
    return head, openings, len(clipped)-len(openings)


def build():
    original, _, _ = build_handle()
    tray = build_tray(original)
    head, openings, dropped = build_head()
    return tray.union(head), tray, original, build_lid(), openings, dropped


def footprint(shape):
    vertices, _ = shape.val().tessellate(0.2)
    return np.array([v.toTuple() for v in vertices])[:, :2]


def best_rotation(points):
    """Angle about Z that minimises the larger bed extent."""
    def extent(angle):
        a = np.deg2rad(angle)
        rotated = points @ np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]])
        return rotated.max(axis=0)-rotated.min(axis=0)
    angle = min(np.arange(0, 90.01, 0.5), key=lambda a: extent(a).max())
    return angle, extent(angle)


def overlap(a, b):
    return a.intersect(b).val().Volume()


def validate(paddle, original, lid, openings, dropped):
    for name, shape in (("paddle", paddle), ("lid", lid)):
        assert shape.val().isValid(), f"Invalid BREP: {name}"
        assert len(shape.solids().vals()) == 1, f"Disconnected {name}"
    # Below the hinge holes the original compact handle is unchanged.
    keep = box(-50, 50, -1, LENGTH-1, -1, PEG_Z-HOLE_D/2-0.1)
    assert abs(overlap(paddle, keep)-overlap(original, keep)) < 1e-3, "Cavity changed"
    # Hinge: seats closed, pegs stop it lifting off, cannot swing past closed,
    # swings open freely to the nose stop; squeezed arms let it lift out.
    assert overlap(paddle, lid) < 1e-6, "Lid collides when closed"
    assert overlap(paddle, lid.translate((0, 0, 0.5))) > 1e-3, "Pegs do not hold"
    assert overlap(paddle, swing(lid, -1)) > 1e-3, "Lid swings below closed"
    opening = 0
    while opening < 150 and overlap(paddle, swing(lid, opening+5)) < 1e-6:
        opening += 5
    assert opening >= 85, f"Lid only opens {opening}°"
    squeezed = build_lid(squeeze=RELEASE)
    for dz in (0, 2, 6, 15):
        assert overlap(paddle, squeezed.translate((0, 0, dz))) < 1e-6, f"Jams at {dz} mm"
    envelopes = {
        "breadboard": box(-BREADBOARD_WIDTH/2, BREADBOARD_WIDTH/2, BREADBOARD_START,
                          BREADBOARD_START+BREADBOARD_LENGTH, FLOOR+0.5,
                          FLOOR+0.5+BREADBOARD_HEIGHT),
        "Pico": box(-PICO_WIDTH/2, PICO_WIDTH/2, PICO_START, PICO_START+PICO_LENGTH,
                    FLOOR+0.5+BREADBOARD_HEIGHT, 26.7),
        "USB corridor": box(-8, 8, -20, 4, 8, 26.7),
    }
    for name, envelope in envelopes.items():
        for part in (paddle, lid):
            assert overlap(part, envelope) < 1e-6, f"{name} clearance"
    bb = paddle.val().BoundingBox()
    angle, extent = best_rotation(footprint(paddle))
    assert extent.max()+2*BRIM <= BED and bb.zlen < BED, "Does not fit the bed"
    volume = paddle.val().Volume()/1000
    print(f"paddle: {bb.xlen:.1f} x {bb.ylen:.1f} x {bb.zlen:.1f} mm; solid {volume:.1f} "
          f"cm^3 ≈ {volume*PLA_DENSITY:.0f} g PLA at 100% (geometry, not slicer)")
    lb = lid.val().BoundingBox()
    print(f"lid: {lb.xlen:.1f} x {lb.ylen:.1f} x {lb.zlen:.1f} mm; "
          f"{lid.val().Volume()/1000*PLA_DENSITY:.0f} g")
    print(f"Bed: rotate {angle:.1f}° about Z -> {extent[0]:.1f} x {extent[1]:.1f} mm "
          f"footprint; fits {BED:.0f} mm bed with {BRIM:.0f} mm brim.")
    smallest = min(s.Volume() for s in openings)/(THICKNESS+2)
    print(f"Honeycomb: {len(openings)} through-openings ({CELL:.1f} mm across flats, "
          f"{RIB:.1f} mm ribs); smallest clipped opening {smallest:.1f} mm^2; "
          f"{dropped} edge slivers left solid.")
    print(f"Head plane Z 0..{THICKNESS:.1f}; centre {HEIGHT/2-THICKNESS/2:.1f} mm "
          "below grip centre.")
    strain = 1.5*(WIDTH/2-ARM_INNER)*RELEASE/ARM_LENGTH**2
    print(f"Hinge: axis Y={PEG_Y:.1f}, Z={PEG_Z:.1f}; lid swings open {opening}° "
          f"(next 5° hits the nose stop). Assembly squeeze {RELEASE:.2f} mm per arm, "
          f"bending strain ≈ {strain*100:.1f}% (estimate).")
    print("Checks passed: valid single solids, cavity unchanged below the hinge holes, "
          "lid closes/held by pegs/swings open/lifts out when squeezed, component "
          "clearances, bed fit.")
    return angle, opening


def genus(path):
    return (2-trimesh.load_mesh(path).euler_number)//2


def export_stl(shape, name, expected_genus=None):
    path = OUT / f"{name}.stl"
    cq.exporters.export(shape, str(path), tolerance=0.05, angularTolerance=0.1)
    mesh = trimesh.load_mesh(path)
    assert mesh.is_watertight and mesh.is_winding_consistent and mesh.volume > 0
    assert len(mesh.split()) == 1
    assert max(mesh.extents[:2])+2*BRIM <= BED
    if expected_genus is not None:
        assert genus(path) == expected_genus, f"{name}: genus {genus(path)}"
    print(f"{path.name}: closed single mesh, {len(mesh.faces)} triangles, "
          f"genus {genus(path)}")
    return path


def section_triangles(shape, y):
    """Triangles of the shape's cut face at Y=y, as (X, Z) polygons."""
    piece = shape.intersect(box(-60, 60, y, y+0.01, -10, 40))
    vertices, faces = piece.val().tessellate(0.05)
    triangles = np.array([v.toTuple() for v in vertices])[np.array(faces)]
    return triangles[:, :, [0, 2]]


def preview(paddle, lid, openings, angle, opening):
    bg, ink, soft, orange, slate = "#f1f4f3", "#194842", "#48655e", "#d08a3c", "#657c8b"
    fig = plt.figure(figsize=(15, 9), facecolor=bg)
    grid = fig.add_gridspec(2, 2, width_ratios=(1.15, 1), height_ratios=(2.2, 1))
    elev, azim = np.deg2rad((38, -62))
    camera = np.array([np.cos(elev)*np.cos(azim), np.cos(elev)*np.sin(azim), np.sin(elev)])
    ax = fig.add_subplot(grid[:, 0], projection="3d")
    ax.set_facecolor(bg)
    opened = swing(lid, 70)
    for shape, color in ((paddle, orange), (opened, slate)):
        vertices, faces = shape.val().tessellate(0.2)
        triangles = np.array([v.toTuple() for v in vertices])[np.array(faces)]
        normals = np.cross(triangles[:, 1]-triangles[:, 0], triangles[:, 2]-triangles[:, 0])
        triangles = triangles[normals @ camera > 1e-8]
        ax.add_collection3d(Poly3DCollection(triangles, facecolors=color,
                                             linewidths=0, shade=True))
    ax.set(xlim=(-70, 70), ylim=(-10, FACE_Y1), zlim=(-15, 75))
    ax.set_box_aspect((140, FACE_Y1+10, 90), zoom=1.3)
    ax.view_init(elev=38, azim=-62)
    ax.set_axis_off()
    ax.set_title(f"LID SWUNG OPEN 70° OF {opening}° ABOUT THE HINGE PEGS", fontsize=11,
                 loc="left", color=ink)

    top = fig.add_subplot(grid[0, 1])
    top.set_facecolor(bg)
    for shape, color in ((paddle, orange), (lid, slate)):
        vertices, faces = shape.val().tessellate(0.2)
        triangles = np.array([v.toTuple() for v in vertices])[np.array(faces)]
        normals = np.cross(triangles[:, 1]-triangles[:, 0], triangles[:, 2]-triangles[:, 0])
        up = triangles[normals[:, 2] > 1e-8]
        top.add_collection(PolyCollection(up[:, :, :2], facecolors=color, edgecolors=color,
                                          linewidths=0.1))
    for start, end, label, pos, rot in [
            ((-FACE_WIDTH/2, FACE_Y1+6), (FACE_WIDTH/2, FACE_Y1+6),
             f"{FACE_WIDTH:.0f} mm", (0, FACE_Y1+11), 0),
            ((-FACE_WIDTH/2-8, 0), (-FACE_WIDTH/2-8, FACE_Y1),
             f"{FACE_Y1:.0f} mm overall", (-FACE_WIDTH/2-14, FACE_Y1/2), 90)]:
        top.annotate("", xy=start, xytext=end, arrowprops={"arrowstyle": "<->", "color": ink})
        top.text(*pos, label, rotation=rot, ha="center", va="center", color=ink, fontsize=9)
    for xy, text in [((FACE_WIDTH/2-10, FACE_Y1-35), f"{len(openings)} open hexagons\n"
                      f"{CELL:.0f} mm, {RIB} mm ribs, {THICKNESS:.0f} mm thick"),
                     ((NECK_HALF, LENGTH+5), "Solid neck + gusset\nno bolts"),
                     ((WIDTH/2, PEG_Y), "Hinge pegs in side-wall\nholes; lid swings up"),
                     ((ARM_INNER-SLIT/2, ARM_ROOT+10), "Slits: squeeze sides to\nfit pegs at assembly"),
                     ((0, 15), "Lid covers top;\nUSB hole enclosed")]:
        top.annotate(text, xy=xy, xytext=(FACE_WIDTH/2+18, xy[1]), fontsize=9, color=ink,
                     va="center", arrowprops={"arrowstyle": "-", "color": "#66827a"})
    top.set(xlim=(-FACE_WIDTH/2-22, FACE_WIDTH/2+80), ylim=(-5, FACE_Y1+18), aspect="equal")
    top.set_axis_off()
    top.set_title("TOP VIEW, LID CLOSED", fontsize=11, loc="left", color=ink)

    cut = fig.add_subplot(grid[1, 1])
    cut.set_facecolor(bg)
    y = PEG_Y
    for shape, color in ((paddle, orange), (lid, slate)):
        cut.add_collection(PolyCollection(section_triangles(shape, y), facecolors=color,
                                          edgecolors=color, linewidths=0.2))
    cut.text(WIDTH/2+6, HEIGHT-1, f"{SLIT} mm slits free the arms", fontsize=8,
             color=ink, va="center")
    cut.text(WIDTH/2+6, PEG_Z, f"Ø{PEG_D:.0f} hinge peg in Ø{HOLE_D} hole", fontsize=8,
             color=ink, va="center")
    cut.text(WIDTH/2+6, 10, f"cavity {CAVITY_WIDTH:.1f} mm wide,\nunchanged", fontsize=8,
             color=soft, va="center")
    cut.set(xlim=(-WIDTH/2-3, WIDTH/2+55), ylim=(-2, HEIGHT+2), aspect="equal")
    cut.set_axis_off()
    cut.set_title(f"CROSS-SECTION AT Y = {y:.0f} mm", fontsize=11, loc="left", color=ink)

    fig.suptitle("PICOL / ball — one-piece paddle, hinged lid", fontsize=22,
                 color="#153d3c", x=0.04, ha="left")
    fig.text(0.04, 0.04, f"Nominal CAD for 0.4 mm nozzle PLA. paddle.stl is pre-rotated "
             f"{angle:.1f}° for the 192 mm bed; print paddle_lid.stl top face down. "
             "Fit, hinge feel and slicer weight are unverified.", color=soft, fontsize=10)
    fig.subplots_adjust(left=0.02, right=0.99, top=0.90, bottom=0.08, wspace=0.02,
                        hspace=0.15)
    fig.savefig(OUT / "paddle_preview.png", dpi=150)
    plt.close(fig)


def main():
    paddle, tray, original, lid, openings, dropped = build()
    angle, opening = validate(paddle, original, lid, openings, dropped)
    reference = export_stl(tray, "_tray_genus")
    base = genus(reference)
    reference.unlink()
    export_stl(paddle.rotate((0, 0, 0), (0, 0, 1), angle), "paddle", base+len(openings))
    print(f"  genus = {base} tray openings + {len(openings)} honeycomb through-openings")
    # Print the lid top face down; skirts and pegs point up.
    lid_print = lid.rotate((0, 0, 0), (0, 1, 0), 180).translate((0, 0, HEIGHT))
    export_stl(lid_print, "paddle_lid", 0)
    assembly = cq.Assembly(name="PICOL_paddle")
    assembly.add(paddle, name="paddle", color=cq.Color(0.82, 0.54, 0.24))
    assembly.add(lid, name="lid", color=cq.Color(0.40, 0.49, 0.55))
    step = OUT / "paddle.step"
    assembly.export(str(step))
    step.write_text("\n".join(line.rstrip() for line in step.read_text().splitlines())+"\n")
    assert len(cq.importers.importStep(str(step)).solids().vals()) == 2
    print("paddle.step: paddle and lid round-trip 2 solids.")
    preview(paddle, lid, openings, angle, opening)


if __name__ == "__main__":
    main()
