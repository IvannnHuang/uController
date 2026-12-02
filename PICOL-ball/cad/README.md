# Handle fit prototype

First print: a header-friendly tray and removable cover. The head is deferred.
This is a component-fit prototype; impact strength and retention are untested.

![Handle geometry and board layout](handle_preview.png)

## Files

- [Tray STL](handle_tray.stl): flat floor down, cavity up.
- [Cover STL](handle_cover.stl): already flipped for printing, lip up.
- [STEP assembly](handle.step): tray and cover in assembled positions.
- [Parametric source](handle.py): dimensions in millimetres; overwrites exports.

Import the two STL files into the slicer at **100% scale, millimetres**.
They are separate parts, each positioned on Z=0. Arrange side-by-side; do not
import at their original overlapping XY positions as one assembled object.

## Dimensions and assumptions

| Feature | Nominal dimension |
| --- | --- |
| Grip, excluding head tab | 140 × 36 × 30.4 mm |
| Tray print bounds | 164 × 36 × 28 mm |
| Cover print bounds | 140 × 34.8 × 3.6 mm |
| Main cavity | 113 × 30 × 24.8 mm |
| Floor / straight side walls | 3.2 / 3 mm |
| Pico PCB | 51 × 21 mm |
| Example Pico underside above cavity floor | 6.5 mm, adjustable with spacers |
| Height above example Pico PCB top to cover | 17.3 mm, away from lip |
| MPU breakout footprint | 25 × 18 mm, user measurement |
| Space between board ends | 23 mm |
| USB exit | 18 mm wide, open to tray rim |
| BOOTSEL cover window | 20 × 22 mm, open at butt |
| Cover alignment lip | 0.3 mm side gap; 1.2 mm engagement |
| Future head tab | 22 × 24 × 12 mm |
| Tab holes | Ø4.4 mm; 10 mm centre spacing |

The [official Pico 2 mechanical specification](https://pip-assets.raspberrypi.com/categories/1005-raspberry-pi-pico-2/documents/RP-008299-DS-1-pico-2-datasheet.pdf)
specifies a **51 × 21 × 1 mm PCB**. The 1 mm is the PCB thickness, not the populated
board height. The user's approximate 1 mm USB overhang is accommodated by the
open butt channel. The board's USB-side PCB edge sits 4 mm from the butt.

The reported 9 mm Pico/header height and 5 mm MPU height are measurements of the
current boards, not confirmed totals with jumper housings and bent wires. Leave
extra room for either plug-on or soldered wiring, as requested. A future 6 mm
soldered assembly is an estimate until measured, including bottom solder joints.

There are no fixed board posts: use removable insulating spacers/pads and ties
or tape, choosing the PCB height for the direction of the headers. One checked
layout puts the PCB underside at Z=9.7 mm; downward 6 mm pins stop at Z=3.7 mm,
0.5 mm above the floor. An alternative with plug-on housings below the board
raises its underside to Z=19.2 mm, reserving 15.5 mm below for pins, housings
and wire routing, and an upper component envelope to Z=24.7 mm. These are
alternative arrangements, not simultaneous board placements. Measure yours.

The checked upper Pico/wire envelope reaches Z=26.7 mm, leaving 1.3 mm to the
cover; the MPU/wire envelope reaches Z=25.2 mm. These are available design
envelopes, not measured jumper dimensions. A bulky housing or stiff wire bend
may still exceed them. The lid can be left off during the first fit check.

## Assembly and first print

1. Start with 0.20 mm layers, four walls, five top/bottom layers, 15–20% infill.
2. Print tray cavity-up and cover lip-up as exported; no support is intended.
3. Preview the 4 mm floor-slot bridges in the slicer. Both parts fit a 192 mm bed.
4. Dry-fit the unpowered Pico, USB toward the butt, component face toward lid.
5. Fit MPU at Y=78–103 mm. Confirm its printed axes against the existing setup.
6. Set board heights using insulating spacers; restrain with tape/small ties.
7. Route wires through the middle gap; keep BOOTSEL and the connector clear.
8. Plug in the actual USB cable and press BOOTSEL through the window.
9. Seat the cover; use tape or elastic bands around Y≈63 and Y≈110 mm.

PLA is a reasonable starting material for the bench fit. The head and play-load
joint are not yet validated. These slicer settings are a starting point, not a
machine-specific print profile. No filament brand or nozzle size was supplied.

Three pairs of 2 × 4 mm floor slots accept small ties at Y=28, 46 and 90 mm.
Their underside channels are 1 mm deep. Use ties no thicker than that to avoid
protruding below the grip; do not tighten across components or connector bodies.
Board retention must prevent the MPU moving independently during tracking.
Keep any foam thin and firm; the IMU must not wobble on a soft cushion.

The removable lid uses an alignment lip, **not a snap fit**. The open window leaves
BOOTSEL accessible with the lid on. The GP15 external button has no dedicated
mount yet because its body and mounting dimensions have not been supplied.

## Future head interface

The tab runs from Y=140 to 164 mm, X=−11 to +11 mm, Z=0 to 12 mm. Hole centres are
X=0, Y=147 and 157 mm; their axes run through Z. The intended follow-up is a
fork on the head with two M4 bolts and nuts. Fork clearance and bolt length will
be set with that design; head hardware is not needed to print this handle.

A keyed two-bolt connection gives a simple first assembly without small printed
threads. Its strength has not been calculated or physically verified. The
honeycomb head, fork, and any joint fit coupon are future work, not hidden parts
of this print. The eventual head must also fit the 192 mm build volume; a full
one-piece paddle will need a size/orientation check and may require splitting.

## Edit and regenerate

With [uv](https://docs.astral.sh/uv/) installed:

```sh
uv run PICOL-ball/cad/handle.py
```

Run from the repository root; dependencies live in uv's external cache, not in
this folder. The script pins CadQuery, trimesh and Matplotlib and generates the
same four output files. Change current files and use Git history for revisions.
The STEP stores solid geometry; the Python file preserves the editable parameters.
The board positions and cutout layout are explicit in `build()`; large parameter
changes may require adjusting those features together.

The generator checks valid single solids, manifold STL meshes, print bounds,
assembled-lid interference, and specified component/access envelopes. It also
renders the actual geometry in the left preview and an illustrative board layout
on the right. These checks do not establish physical fit, print quality, impact
strength, or accurate IMU mounting. No sensor-axis code is changed.
