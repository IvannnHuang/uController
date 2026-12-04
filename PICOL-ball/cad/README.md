# Compact handle fit prototype

Revised December 3: walls 25% thinner, grip 20% wider, and grip one-third shorter.
The floor and cover are also 25% thinner. Assembled height and head-tab dimensions
are retained. This is a fit prototype; physical fit and strength remain unverified.

![Compact handle geometry and breadboard layout](handle_preview.png)

## Head follow-up

The user reports printing this handle. See the [open honeycomb head plan](head_plan.md)
for the honeycomb lattice. Current design: one-piece tray and head with a
hinged lid (pegs in side-wall holes) in [paddle.py](paddle.py) ([preview](paddle_preview.png),
[paddle STL](paddle.stl) pre-rotated 45° for the bed, [lid STL](paddle_lid.stl)).
The cover below does not fit it.

## Files

- [Tray STL](handle_tray.stl): flat floor down, cavity up.
- [Cover STL](handle_cover.stl): already flipped for printing, lip up.
- [STEP assembly](handle.step): tray and cover assembled.
- [Parametric source](handle.py): millimetres; overwrites the same exports.

Import STLs at **100% scale, millimetres**. Arrange them side-by-side as separate
parts; their original XY positions overlap. Both sit at Z=0 and fit the 192 mm bed.
Older geometry remains in Git commit `97090c0`; no duplicate version folder is kept.

## Revised dimensions

Dimensions below are length × width × height unless stated otherwise.

| Feature | Previous | Current |
| --- | --- | --- |
| Grip body | 140 × 36 × 30.4 mm | 93.33 × 43.2 × 30.4 mm |
| Tray including tab | 164 × 36 × 28 mm | 117.33 × 43.2 × 28.6 mm |
| Cover print bounds | 140 × 34.8 × 3.6 mm | 93.33 × 42.3 × 3 mm |
| Straight side wall | 3 mm | 2.25 mm |
| Floor | 3.2 mm | 2.4 mm |
| Cover plate | 2.4 mm | 1.8 mm |
| Cavity width | 30 mm | 38.7 mm |
| Cavity depth to cover plate | 24.8 mm | 26.2 mm |
| Head tab | 24 × 22 × 12 mm | Unchanged |

The cavity runs from Y=2.25 to 69.33 mm with clipped butt corners. Its full-width
rectangular portion starts at Y=5.93 mm: **63.40 × 38.7 mm**. Below the cover's
alignment lip, available height is **25 mm**. The lip has a 0.3 mm side gap,
1.2 mm wall and 1.2 mm engagement; it aligns the cover without snapping shut.

The grip-body length is shortened by one-third. Including the unchanged 24 mm
tab, the total length changes from 164 to 117.33 mm. Height stays 30.4 mm; the
thinner cover moves the tray rim upward to Z=28.6 mm.

## Breadboard and electronics fit

The user supplied a breadboard size of **46 × 36 × 10 mm**, believed to be its
outside dimensions, with the Pico overhanging by approximately three headers.
Using three 2.54 mm pitches gives an estimated **7.62 mm overhang**. Verify the
actual edge-to-edge measurement; the description is approximate.

The illustrated layout keeps the Pico USB-side PCB edge at Y=4 mm. The breadboard
starts at Y=11.62 and ends at Y=57.62 mm; the 51 mm Pico ends at Y=55 mm. The
combined footprint is about 53.62 mm long. The breadboard has **1.35 mm clearance
per side**, with about 11.71 mm of cavity behind it in this placement.

This checks the breadboard body and an illustrative Pico clearance envelope.
It does **not** establish fit of the complete Pico + MPU + wire assembly: its
actual height, MPU location, adhesive feet, and wire bends are unmeasured.
A 10 mm breadboard leaves 15 mm beneath the lip before mounting pads and all
additional electronics are counted. With the modeled 0.5 mm mounting allowance,
14.5 mm remains. Measure the populated assembly before printing the cover.

The [official Pico 2 mechanical specification](https://pip-assets.raspberrypi.com/categories/1005-raspberry-pi-pico-2/documents/RP-008299-DS-1-pico-2-datasheet.pdf)
gives a 51 × 21 × 1 mm PCB. The 1 mm is bare PCB thickness, not assembled height.
The user's earlier 9 mm Pico/header and 5 mm MPU measurements exclude any
unmeasured jumper housings and wire bends. A future 6 mm soldered height remains
an estimate. The former end-to-end Pico/MPU layout is superseded by the compact
breadboard arrangement; the preview does not invent an MPU mounting position.

USB exits through an 18 mm wide butt opening. The cover has a 20 × 22 mm
open-ended BOOTSEL window. Keep the Pico centred with USB toward the butt;
a different breadboard placement may require moving these openings.

## Print and assemble

1. Slice at 100% scale with tray cavity-up and cover lip-up as exported.
2. Print the tray first to check the actual breadboard and grip size.
3. Check the 4 mm floor-slot bridges; supports are not intended.
4. Dry-fit the unpowered breadboard, Pico, MPU, and wires together.
5. Secure the breadboard with nonconductive mounting tape/pads.
6. Check full USB insertion and BOOTSEL reach with the actual assembly.
7. Fit the cover only after checking wire bends and total assembly height.
8. Hold the cover with tape or elastic bands around Y≈35 and Y≈76 mm.

For the quick fit check discussed previously, a starting point with a 0.4 mm
nozzle is a supported 0.28 mm draft preset, two wall loops, three top/bottom
layers and 8–10% infill. Inspect the sliced floor and cover before printing.
These are fit-check settings, not a validated play-load profile. No exact print
time or filament mass is claimed without the user's slicer/printer configuration.

Three pairs of 2 × 4 mm tie slots are at Y=20, 42 and 62 mm. Their underside
channels are 1 mm deep, leaving 1.4 mm of floor above the channels. The 36 mm
breadboard partly covers the slots, so adhesive mounting is the default; only
use ties if the actual board/pad arrangement leaves a clear path. Do not force
ties against pins or components. Secure the MPU against independent movement.

There are no fixed board posts or a dedicated GP15 button mount. The external
button dimensions are still unknown. Confirm sensor axes after remounting.

## Future head interface

The tab runs from Y=93.33 to 117.33 mm, X=−11 to +11 mm, Z=0 to 12 mm. The
Ø4.4 mm through-holes are at X=0, Y=100.33 and 110.33 mm (10 mm spacing).
Tab dimensions and hole offsets relative to its root are unchanged. The future
head can use a fork and two M4 bolts/nuts, with clearance and bolt length set
when that fork is designed. Head/fork geometry and impact strength remain pending.

## Regenerate and verify

From the repository root, with [uv](https://docs.astral.sh/uv/) installed:

```sh
uv run PICOL-ball/cad/handle.py
```

Dependencies are pinned in the script and cached outside the repo. The same
four artifacts are overwritten. STEP preserves solids; Python preserves design
parameters. The outline, cavity, cover lip and joint positions derive from the
new dimensions; hardware openings retain their actual sizes.

The generator checks requested ratios, valid single solids, watertight STL
meshes, bed bounds, tray/cover interference, breadboard and illustrative Pico
clearances, USB/BOOTSEL corridors, and STEP round-trip solid volumes. The dashed
preview box is a clearance gauge, not measured electronics. These are geometric
checks, not a slicer toolpath, physical fit, or strength test.
