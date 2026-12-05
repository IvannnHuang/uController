# /// script
# requires-python = ">=3.11,<3.13"
# dependencies = ["cadquery==2.8.0", "trimesh==5.2.2", "matplotlib==3.11.0"]
# ///
"""One-piece PICOL-ball paddle with a hinged lid, millimetres.

A slim, fully rounded grip sized around the Pico 2 + MPU-6050 stack (hot-glued
to the floor) merges into an open honeycomb head; both print flat as one piece.
A lid covers the grip and swings open on two pegs moulded on the lid, which pass
through holes in the side walls near the head end and stand slightly proud.
The lid has no slits: to fit or remove it, squeeze its sides so the skirts flex
inward and the pegs slide down grooves in the side walls. The side walls rise
to full height beside the hinge. The lid's head end is
rounded about the hinge axis and the raised nose stops it at about 90 degrees.
There is no latch.

Run from the repository root: uv run PICOL-ball/cad/paddle.py
Overwrites paddle.stl, paddle_lid.stl, paddle.step and paddle_preview.png.
CAD frame: X across grip, Y butt -> head, Z floor -> lid. paddle.stl is rotated
about Z to fit the bed; the STEP keeps the CAD frame.
Nominal CAD only: fit, hinge feel and strength still need physical checks.
"""
from pathlib import Path
import cadquery as cq
import numpy as np
import trimesh
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
from matplotlib.patches import Rectangle
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
from handle import box, LENGTH, BED

OUT = Path(__file__).resolve().parent

# Electronics stack (owner measurement): Pico 51 mm long, 25 mm wide where the
# IMU overhangs, 8-9 mm tall, hot-glued to the floor with USB toward the butt.
STACK_L, STACK_W, STACK_H, GLUE = 51.0, 25.0, 9.0, 0.5
SIDE_GAP, TOP_GAP = 1.0, 1.5         # wire and placement room
WALL, FLOOR, LID_T = 2.0, 1.6, 1.8
A = STACK_W/2+SIDE_GAP               # inner face of each side wall
WIDTH = 2*(A+WALL)
SPLIT = FLOOR+GLUE+STACK_H+TOP_GAP   # wall top / lid underside
HEIGHT = SPLIT+LID_T
STACK_Y0 = WALL+SIDE_GAP
STACK_Y1 = STACK_Y0+STACK_L
USB_W = 13.0                         # cable plug opening through the butt wall
# Comfort rounding: plan-view butt corners, long top and bottom edges.
BUTT_R, TOP_R, BOTTOM_R = 5.0, 3.0, 2.5

# Hinged lid. The hinge axis runs along X through both pegs. Lid points within
# HINGE_R of the axis may lie on its head side; everything else lies on the
# butt side, so the lid can swing open. The hinge zone sits beyond the
# electronics so the skirts never sweep through them.
CLEAR = 0.3                          # running clearance
SKIRT_T, SKIRT_HALF = 1.0, 2.6       # skirt around each peg
PEG_D, HOLE_D, PEG_TIP, PEG_PROUD = 4.0, 4.4, 0.5, 2.0
PEG_Z = SPLIT-1.4-HOLE_D/2           # wall above each hole (raised to full height)
HINGE_R = HEIGHT-PEG_Z
PEG_Y = STACK_Y1+0.5+np.hypot(SKIRT_HALF, SKIRT_HALF)
CAVITY_END = PEG_Y+HINGE_R+CLEAR     # open lid clears the nose by CLEAR
SKIRT_OUT = A-CLEAR
PEG_OUT = WIDTH/2+PEG_PROUD          # pegs pass through the wall and stand proud
# Beside the hinge the side walls rise to full height from ARM_ROOT; the lid's
# strips over the walls end WALL_GAP before them. No slits (owner decision):
# fitting relies on the lid and skirts flexing.
ARM_INNER, ARM_LENGTH, WALL_GAP = SKIRT_OUT-SKIRT_T, 16.0, 1.0
ARM_ROOT = PEG_Y-ARM_LENGTH
# A groove in each wall's inner face runs from the top down to the hole, so a
# peg only has to retract to the groove floor to drop in or lift out. The outer
# WALL-GROOVE skin above the hole keeps the peg captured.
GROOVE = 1.4
RELEASE = PEG_OUT-(A+GROOVE)+CLEAR   # squeeze needed for a peg tip to clear

# Head lies on the bed in the tray floor plane, so it prints flat without
# support. Its mid-plane is therefore below the grip centre.
THICKNESS = HEIGHT                   # head and neck flush with the grip
FACE_WIDTH, FACE_LENGTH, NECK_EXPOSED = 100.0, 105.0, 10.0
FACE_Y0 = LENGTH+NECK_EXPOSED
FACE_Y1 = FACE_Y0+FACE_LENGTH
TOP_RADIUS, BOTTOM_RADIUS, BORDER, NECK_FILLET = 35.0, 20.0, 4.0, 5.0
NECK_HALF = WIDTH/2                  # neck continues the grip section
THROAT = [(-NECK_HALF, LENGTH-6), (NECK_HALF, LENGTH-6), (NECK_HALF, FACE_Y0+2),
          (24.0, FACE_Y0+12), (-24.0, FACE_Y0+12), (-NECK_HALF, FACE_Y0+2)]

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


def outer_body():
    """Grip, neck and head outline as one flush body, every outer edge rounded."""
    w = WIDTH/2
    grip = box(-w, w, 0, FACE_Y0+12, 0, HEIGHT).edges("|Z and <Y").fillet(BUTT_R)
    face = rounded_rect(FACE_WIDTH, FACE_Y0, FACE_Y1, BOTTOM_RADIUS, TOP_RADIUS,
                        0, HEIGHT)
    body = grip.union(face)
    for x in (-w, w):
        corner = cq.selectors.BoxSelector((x-0.5, FACE_Y0-0.5, -1),
                                          (x+0.5, FACE_Y0+0.5, HEIGHT+1))
        body = body.edges(corner).fillet(NECK_FILLET)
    body = body.faces(">Z").edges().fillet(TOP_R)
    return body.faces("<Z").edges().fillet(BOTTOM_R)


def build_tray(body):
    """Grip below the lid, electronics pocket, USB opening and hinge holes.
    The nose beyond the pocket stays full height, flush with the closed lid."""
    tray = body.cut(box(-50, 50, -1, CAVITY_END, SPLIT, HEIGHT+1))
    pocket = box(-A, A, WALL, CAVITY_END, FLOOR, HEIGHT+1)
    tray = tray.cut(pocket.edges("|Z and <Y").fillet(BUTT_R-WALL))
    tray = tray.cut(box(-USB_W/2, USB_W/2, -1, WALL+1, FLOOR, HEIGHT+1))
    for side in (-1, 1):
        raised = box(*sorted((side*A, side*50)), ARM_ROOT, CAVITY_END, SPLIT-0.01, HEIGHT)
        tray = tray.union(body.intersect(raised))
    for side in (-1, 1):
        tray = tray.cut(x_rod(HOLE_D/2, PEG_Y, PEG_Z, side*(A-0.5), side*(WIDTH/2+1)))
        tray = tray.cut(box(*sorted((side*(A-0.5), side*(A+GROOVE))),
                            PEG_Y-HOLE_D/2, PEG_Y+HOLE_D/2, PEG_Z, HEIGHT+1))
    return tray


def arm_parts(side):
    """One arm's skirt and moulded hinge peg."""
    skirt = box(*sorted((side*ARM_INNER, side*SKIRT_OUT)), PEG_Y-SKIRT_HALF,
                PEG_Y+SKIRT_HALF, PEG_Z-SKIRT_HALF, SPLIT+0.01)
    peg = x_rod(PEG_D/2, PEG_Y, PEG_Z, side*(SKIRT_OUT-0.5), side*PEG_OUT)
    peg = peg.faces(">X" if side > 0 else "<X").chamfer(PEG_TIP)
    return skirt.union(peg)


def swing_envelope():
    """Space a closed lid may occupy and still swing open."""
    return box(-50, 50, -5, PEG_Y, 0, 40).union(x_rod(HINGE_R, PEG_Y, PEG_Z, -30, 30))


def build_lid(body, squeeze=0.0):
    """Closed lid. squeeze>0 moves both skirts and pegs inward rigidly,
    approximating the squeezed fitting state for clearance checks only."""
    cap = body.intersect(box(-50, 50, -1, CAVITY_END, SPLIT, HEIGHT+1))
    for side in (-1, 1):
        cap = cap.cut(box(*sorted((side*SKIRT_OUT, side*30)), ARM_ROOT-WALL_GAP,
                          LENGTH+1, SPLIT-0.01, HEIGHT+1))
    envelope = swing_envelope()
    if not squeeze:
        return cap.union(arm_parts(-1)).union(arm_parts(1)).intersect(envelope)
    parts = [cap.intersect(envelope).val()]
    for side in (-1, 1):
        parts.append(arm_parts(side).intersect(envelope)
                     .translate((-side*squeeze, 0, 0)).val())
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


def honeycomb():
    """Through-open hex cells inside the face border, clear of the throat."""
    inner = rounded_rect(FACE_WIDTH-2*BORDER, FACE_Y0+BORDER, FACE_Y1-BORDER,
                         BOTTOM_RADIUS-BORDER, TOP_RADIUS-BORDER, -1, THICKNESS+1)
    region = inner.cut(prism(THROAT, -2, THICKNESS+2))
    cells = (cq.Workplane("XY").pushPoints(cell_centres())
             .polygon(6, 2*CELL/np.sqrt(3)).extrude(THICKNESS+2).translate((0, 0, -1)))
    clipped = cells.intersect(region).solids().vals()
    openings = [s for s in clipped
                if s.Volume() >= MIN_CELL_FRACTION*CELL_AREA*(THICKNESS+2)]
    return openings, len(clipped)-len(openings)


def build():
    body = outer_body()
    tray = build_tray(body)
    openings, dropped = honeycomb()
    paddle = tray.cut(cq.Compound.makeCompound(openings))
    return paddle, tray, body, build_lid(body), openings, dropped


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


def stack_envelope():
    return box(-STACK_W/2, STACK_W/2, STACK_Y0, STACK_Y1, FLOOR, FLOOR+GLUE+STACK_H)


def validate(paddle, body, lid, openings, dropped):
    for name, shape in (("paddle", paddle), ("lid", lid)):
        assert shape.val().isValid(), f"Invalid BREP: {name}"
        assert len(shape.solids().vals()) == 1, f"Disconnected {name}"
    # Hinge: closes, pegs stop it lifting, cannot swing past closed, swings
    # open to the nose stop without touching the electronics; with the skirts
    # squeezed in it lifts out along the wall grooves.
    hinged = lid
    assert overlap(paddle, lid) < 1e-6, "Lid collides when closed"
    assert overlap(paddle, lid.translate((0, 0, 0.5))) > 1e-3, "Pegs do not hold"
    assert overlap(paddle, swing(lid, -1)) > 1e-3, "Lid swings below closed"
    stack = stack_envelope()
    usb = box(-USB_W/2+1, USB_W/2-1, -20, STACK_Y0, FLOOR+1, SPLIT-1)
    for part, label in ((paddle, "paddle"), (hinged, "lid")):
        assert overlap(part, stack) < 1e-6, f"{label} hits the electronics"
        assert overlap(part, usb) < 1e-6, f"{label} blocks the USB plug"
    opening = 0
    while opening < 150 and overlap(paddle, swing(hinged, opening+5)) < 1e-6:
        opening += 5
        assert overlap(stack, swing(hinged, opening)) < 1e-6, f"Lid hits stack at {opening}°"
    assert opening >= 85, f"Lid only opens {opening}°"
    squeezed = build_lid(body, squeeze=RELEASE)
    for dz in (0, 2, 6, 15):
        assert overlap(paddle, squeezed.translate((0, 0, dz))) < 1e-6, f"Jams at {dz} mm"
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
    print(f"Grip: {WIDTH:.1f} x {HEIGHT:.1f} mm section, {LENGTH:.1f} mm long; "
          f"inner box {2*A:.1f} wide x {SPLIT-FLOOR:.1f} deep x {CAVITY_END-WALL:.1f} long "
          f"(stack {STACK_L:.0f} x {STACK_W:.0f} x {STACK_H:.0f}).")
    print(f"Neck and head flush with the grip: {WIDTH:.0f} mm wide neck, "
          f"{THICKNESS:.1f} mm thick throughout.")
    print(f"Hinge: axis Y={PEG_Y:.1f}, Z={PEG_Z:.1f}; lid swings open {opening}° "
          f"(next 5° hits the nose stop). Ø{PEG_D:.0f} pegs through Ø{HOLE_D} wall holes, "
          f"{PEG_PROUD} mm proud.")
    print(f"Fitting: no slits; each skirt must flex {RELEASE:.1f} mm inward for its peg to "
          "drop down the wall groove (flex not verified).")
    print("Checks passed: valid single solids; lid closes, pegs hold, swings open "
          "without touching the electronics, lifts out when squeezed; stack and USB "
          "clearances; bed fit.")
    return angle, opening


def genus(path):
    return (2-trimesh.load_mesh(path).euler_number)//2


def export_stl(shape, name, expected_genus=None, bodies=1):
    path = OUT / f"{name}.stl"
    cq.exporters.export(shape, str(path), tolerance=0.05, angularTolerance=0.1)
    mesh = trimesh.load_mesh(path)
    assert mesh.is_watertight and mesh.is_winding_consistent and mesh.volume > 0
    assert len(mesh.split()) == bodies
    assert max(mesh.extents[:2])+2*BRIM <= BED
    if expected_genus is not None:
        assert genus(path) == expected_genus, f"{name}: genus {genus(path)}"
    topology = f"genus {genus(path)}" if bodies == 1 else f"{bodies} separate bodies"
    print(f"{path.name}: closed mesh, {len(mesh.faces)} triangles, {topology}")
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
    ax.set_title(f"LID SWUNG OPEN 70° OF {opening}° ON ITS PEGS", fontsize=11,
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
                      f"{CELL:.0f} mm, {RIB} mm ribs, {THICKNESS:.1f} mm thick"),
                     ((NECK_HALF, LENGTH+5), "Neck flush with grip\nsame section, no bolts"),
                     ((PEG_OUT, PEG_Y), f"Lid pegs {PEG_PROUD:.0f} mm proud;\nlid swings up"),
                     ((SKIRT_OUT, ARM_ROOT+2), "No slits: squeeze lid\nsides to fit the pegs"),
                     ((0, 15), f"Stack {STACK_L:.0f}×{STACK_W:.0f}×{STACK_H:.0f} mm\nhot-glued (dashed)")]:
        top.annotate(text, xy=xy, xytext=(FACE_WIDTH/2+18, xy[1]), fontsize=9, color=ink,
                     va="center", arrowprops={"arrowstyle": "-", "color": "#66827a"})
    top.add_patch(Rectangle((-STACK_W/2, STACK_Y0), STACK_W, STACK_L, facecolor="none",
                            edgecolor="white", linestyle="--", linewidth=1.2))
    top.set(xlim=(-FACE_WIDTH/2-22, FACE_WIDTH/2+80), ylim=(-5, FACE_Y1+18), aspect="equal")
    top.set_axis_off()
    top.set_title("TOP VIEW, LID CLOSED", fontsize=11, loc="left", color=ink)

    cut = fig.add_subplot(grid[1, 1])
    cut.set_facecolor(bg)
    y = PEG_Y
    for shape, color in ((paddle, orange), (lid, slate)):
        cut.add_collection(PolyCollection(section_triangles(shape, y), facecolors=color,
                                          edgecolors=color, linewidths=0.2))
    cut.text(WIDTH/2+6, HEIGHT-1, f"{SKIRT_T} mm skirt, no slit", fontsize=8,
             color=ink, va="center")
    cut.text(WIDTH/2+6, PEG_Z, f"Ø{PEG_D:.0f} peg through Ø{HOLE_D} hole", fontsize=8,
             color=ink, va="center")
    cut.text(WIDTH/2+6, 3, f"grip {WIDTH:.0f} × {HEIGHT:.1f} mm, rounded", fontsize=8,
             color=soft, va="center")
    cut.set(xlim=(-WIDTH/2-3, WIDTH/2+45), ylim=(-2, HEIGHT+2), aspect="equal")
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
    paddle, tray, body, lid, openings, dropped = build()
    angle, opening = validate(paddle, body, lid, openings, dropped)
    reference = export_stl(tray.rotate((0, 0, 0), (0, 0, 1), angle), "_tray_genus")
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
