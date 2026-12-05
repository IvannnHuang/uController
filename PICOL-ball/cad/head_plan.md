# Open honeycomb paddle head — plan

December 4, 2026. **Status: superseded by the one-piece paddle below. The bolt-on head files were deleted at the owner's request (2026-12-04).**
The user reports printing the latest compact handle. Assembly fit and strength
have not been reported. Preserve that printed handle and design the head to it.

## Intended appearance

- Rounded paddle outline with a continuous outer border.
- Fine, visible hexagonal honeycomb throughout the interior.
- Hexagonal openings go completely through the head.
- No continuous front face, back face, sheet, or skin over the honeycomb.
- Only the border, honeycomb ribs, and attachment neck contain material.

This is explicit open CAD geometry, not a solid paddle with slicer honeycomb
infill. Narrow rib/border surfaces remain; the interior has no covering plate.
Smaller cells add more ribs, so finer honeycomb can increase filament usage.

## Existing handle connection

Source: [handle.py](handle.py); compact revision `0cafc08`.

| Feature | Existing nominal geometry |
| --- | --- |
| Protruding tab | 22 mm wide × 24 mm insertion length × 12 mm thick |
| Bolt holes | Two Ø4.4 mm holes, through tab thickness |
| Hole centres from tab root | 7 and 17 mm; 10 mm apart |
| Tab position in handle CAD | X=−11…11; Y=93.33…117.33; Z=0…12 mm |

The head will **slide over this tab** using a matching socket/fork at its neck.
The existing design anticipates two M4 bolts and nuts for retention: slipping
on locates the head, but friction alone is not the planned swing-load fastening.
Do not introduce a twist/thread connection or require a new handle print.

Use a keyed rectangular receiver, insertion lead-in, matching through-holes,
and accessible bolt heads/nuts. Select bolt lengths after sizing the cheeks.
Check full insertion and handle-shoulder clearance in the assembled CAD.
The tab is offset toward one handle face, not centred through its 30.4 mm height.
Inspect that offset before fixing the head plane; an offset neck may be needed
if the head is to align with the grip centre. Do not silently centre the socket.

## Provisional design values

These are starting CAD parameters, not approved dimensions or verified fits.

| Parameter | Starting value |
| --- | --- |
| Entire head footprint, including neck | At most 180 × 170 mm |
| Head thickness | About 18 mm; refine at the joint |
| Outer border width in the face plane | 5 mm |
| Clear hexagon opening, across flats | 6 mm |
| Honeycomb rib thickness | 1.2 mm; check actual nozzle/line width |
| Socket clearance | 0.3 mm per mating side |
| Nominal socket interior | 22.6 mm wide × 12.6 mm thick |
| Socket insertion depth | About 24.5 mm; reconcile stop and hole positions |

Keep the complete print, including neck and any brim, inside the **192 × 192 ×
192 mm** volume. The proposed footprint leaves room for a 5 mm brim. A larger
head would require a different layout or split; do not assume a full-size head
fits this bed. Reinforce the border-to-neck transition locally with fillets.

## Implementation sequence for the next session

1. Confirm printed tab dimensions, printer/nozzle, material, and desired outline.
2. Load current handle STEP; establish receiver placement and head plane.
3. Model a small receiver fit coupon before the full head.
4. Print the coupon; check insertion, play, shoulder clearance and bolt alignment.
5. Adjust receiver clearance from that physical result.
6. Model rounded border and reinforced neck around the fitted receiver.
7. Generate fine hexagonal through-openings inside the border.
8. Join every rib to neighbours/border; remove isolated fragments and thin slivers.
9. Check the assembled head/handle, then export source, STEP, STL and preview.
10. Slice flat; verify every cell stays open on every layer and inspect toolpaths.

Choose receiver geometry/orientation that avoids trapped support in its channel.
Check whether a printable open fork is preferable to a roofed socket before
finalising it. Compare sliced weight/time against cell size and rib thickness;
keep geometric volume separate from actual filament estimates.

## Acceptance and files

- One connected, watertight head mesh; all intended hex holes remain through-open.
- No continuous face sheets and no disconnected decorative honeycomb.
- Entire part/brim fits the bed; no unprintable ribs or inaccessible supports.
- Receiver fits the existing print and both bolts can be inserted and tightened.
- Head clears handle/cover; USB, BOOTSEL and electronics access remain usable.
- Start with gentle handling; impact strength and ball response need testing.

Use `cad/head.py`, `head.step`, `head.stl`, and `head_preview.png` when execution
is requested. Keep the small fit coupon as one purposeful artifact, not version
folders. Revise current files using Git history. Update this plan, project log
and notebook with computational checks separately from physical observations.

## Result, 2026-12-04 (computational checks only)

Owner requested modelling without step 1 measurements; nominal handle CAD,
0.4 mm nozzle and PLA were assumed. Its files (`head.py`, STL, fit coupon,
STEP, preview) were never committed and have since been deleted.

- Roofed socket chosen over an open fork: printed flat, its 22.6 mm roof bridges
  between the side walls with no support; an open fork would leave a
  cantilevered upper cheek.
- Head plane is centred on the tab (Z −3.3…15.3), 9.2 mm below the grip centre.
  Centring on the grip would need a cranked neck; not done.
- Head 150 × 180 × 18.6 mm; 454 through-open hexagons, 6 mm across flats, 1.2 mm
  ribs, 5 mm border; 26 clipped edge cells under 45% area left solid.
- Solid geometry 180 cm³ ≈ 224 g PLA. Ribs print solid, so slicer weight is likely
  similar; not yet sliced.
- Checks passed: valid single solid, fits bed with 5 mm brim, no collision with
  tray or cover, M4 path clear through head and tab, watertight STL whose genus
  equals openings + bolt crossings (every cell open through the full thickness).
- Hardware: 2 × M4×25 bolts, nuts and washers (head is 18.6 mm thick).

**Next action:** print the 30 × 28.5 × 18.6 mm coupon; check insertion, play,
shoulder seating and bolt alignment; then adjust `CLEARANCE` and print the head.

## Revision: one-piece paddle with hinged lid, 2026-12-04 (computational checks only)

Owner found the bolt-on head far too large for the compact handle, has no bolts,
and chose a one-piece paddle. The original cover (no retention, open butt
cutout), a slide-on lid and a snap-on peg lid were replaced by the owner's
design: a lid that rotates open on two pegs in holes through the side walls
near the head end, with slits so the sides squeeze in to fit the pegs. No latch.
[paddle.py](paddle.py) reuses the handle CAD. Outputs: [paddle.stl](paddle.stl)
(pre-rotated 45° for the bed), [paddle_lid.stl](paddle_lid.stl) (top face
down), [paddle.step](paddle.step), [paddle_preview.png](paddle_preview.png).

- Head 100 × 105 mm face, 12 mm thick, 4 mm border; 179 through-open hexagons,
  6 mm across flats, 1.2 mm ribs. Neck flush with the handle end plus a sloped
  gusset. Overall 100 × 208.3 × 30.4 mm, ≈122 g solid PLA; not yet sliced.
- Prints flat, head on the bed; head mid-plane is 9.2 mm below the grip centre.
- Hinge axis Y=63.6, Z=25.0: Ø4 pegs on skirts under the lid in Ø4.4 wall holes,
  1.4 mm of wall above each. The lid's head end is rounded about the axis; the
  nose is raised flush with the closed lid and stops it at 90° open. Lid strips
  over the wall tops end 3.9 mm behind the axis so they clear the walls while
  swinging, leaving a 1.8 mm step on each wall top beside the hinge.
- Owner asked for one slit; a central slit leaves halves too stiff to squeeze,
  so two 2.5 mm slits free a 40 mm arm per side. Squeeze 2.25 mm per arm to fit
  or remove the lid (≈1% estimated bending strain).
- Tray: original compact tray, tab removed, nose raised, two hinge holes. The
  old cover does not fit. `handle.py` was refactored to expose the outer body
  and cavity; its tray volume matches the printed STL.
- Checks passed: valid single solids; closed lid without collision, pegs block a
  0.5 mm lift, cannot swing below closed, swings 0–90° without collision,
  squeezed arms lift out; breadboard, Pico and USB clearances; bed fit;
  watertight STLs with expected genus.
- Nothing holds the lid shut; in play the hand covers it. A light friction or
  catch feature is an open owner decision.

**Next action:** slice and print; check hinge friction, peg fit, squeeze effort
and whether the lid stays shut during swings.

### Slim grip sized to the electronics, 2026-12-04

Owner measured the Pico 2 + MPU-6050 stack at 51 × 25 × 8–9 mm (25 mm where the
IMU overhangs), to be hot-glued to the floor, and asked for a much smaller grip
around it, the same total length, rounded edges, shorter lid slits and pegs
that pass all the way through the wall holes. `paddle.py` no longer reuses the
bolt-on handle geometry.

- Grip 31 × 14.4 mm (was 43.2 × 30.4), 93.3 mm long, all handled edges rounded
  (plan butt corners r5, top edges r3, bottom r2.5); head perimeter r2/r1.
  Head mid-plane now 1.2 mm below the grip centre.
- Inner box 27 wide × 11 deep × 61.9 long: 1 mm side clearance, 0.5 mm glue,
  1.5 mm wire room above the stack; the hinge zone sits beyond the stack so the
  opening lid never sweeps through it. USB opening 13 mm wide at the butt.
- Hinge axis Y=58.2, Z=9.0; pegs Ø4 run flush through 2 mm walls into Ø4.4 holes.
  Slits 26 mm (was 40). Assembly squeeze 2.3 mm per arm, estimated bending
  strain ≈1.9%: near PLA's limit, so fit the lid gently; PETG is safer.
- Overall 100 × 208.3 × 14.4 mm, ≈90 g solid PLA; lid 4 g. Rotated footprint
  177 mm. Checks: lid closes, pegs hold, swings 0–90° clear of the stack, lifts
  out when squeezed; stack and USB clearances; bed fit; watertight STLs.

### Push-in hinge pins instead of squeeze arms, 2026-12-04

Owner asked for even shorter slits and pegs that stick out further. Together
those would need about 8% bending strain in the lid arms (PLA cracks at about
2–3%), so with the owner's go-ahead the moulded pegs became two separate pins.
A snap-down wall slot was rejected because removing the lid would slide its
skirts into the 25 mm stack.

- No slits: the lid never flexes. Skirts under the lid edges carry Ø4.0 holes.
- Pins (`paddle_pins.stl`, print head down): Ø4 shaft through the Ø4.4 wall hole
  into the skirt hole, Ø7 × 1.5 mm rounded head proud of the grip. They push in
  from outside; pull them to remove the lid. Printed skirt holes run slightly
  small, so the pins should be snug in the lid and turn in the wall.
- Checks: lid and pins close without collision, pins fit the skirt holes and
  hold the lid down, lid swings 0–90° clear of the stack, lifts straight out
  once the pins are pulled; STEP holds paddle, lid and both pins.

### Flush neck, 2026-12-04

Owner asked for the neck to be flush with the handle. Grip, neck and head are
now one outline extruded to the grip height and rounded once (top r3, bottom
r2.5): the neck keeps the full 31 mm grip width with no taper, and the head is
14.4 mm thick like the grip, so top and bottom surfaces run flush end to end.
Solid geometry ≈105 g PLA (was ≈90 g). All script checks still pass.

### Moulded lid pegs again, 2026-12-04

Owner rejected the separate pins and asked for pegs on the lid. To keep short
slits with pegs standing proud, each assembly arm is now only the 1.4 mm skirt
strip and the side walls rise to full height beside it (lid strips over the
walls end 1 mm before the raised section).

- Ø4 pegs moulded on the lid skirts pass through the Ø4.4 wall holes and stand
  1.0 mm proud of the grip. No separate parts; `paddle_pins.stl` removed.
- Slits 20 mm long, 3.6 mm wide. Squeeze 3.3 mm per arm to fit; estimated
  bending strain ≈1.7% (1.4 mm arms). Fit gently; PETG is safer than PLA.
- Checks: lid closes, pegs hold, swings 0–90° clear of the stack and the raised
  walls, lifts out when squeezed; stack and USB clearances; bed fit;
  watertight STLs.

### Shorter slits, longer pegs, 2026-12-04

Owner asked again for shorter slits and longer pegs. Slits 16 mm (was 20); pegs
2.0 mm proud of the grip (was 1.0). To keep the squeeze within PLA's range, a
1.4 mm-deep groove in each wall's inner face runs from the top down to the
hole (a 0.6 mm outer skin still captures the peg), and the arms are 1.0 mm
wide. Squeeze 2.9 mm per arm; estimated strain ≈1.7%. All script checks pass.

### No slits, 2026-12-04

Owner removed the slits ("material can bend easily"). The lid is now solid; to
fit or remove it, the sides are squeezed so each skirt flexes 2.9 mm inward and
its peg drops down the wall groove. That flex is not verified computationally;
check it on the first print. All other script checks pass.

