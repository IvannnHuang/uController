# Open honeycomb paddle head — plan

December 4, 2026. **Planning only; do not generate or modify CAD yet.**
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

**Next action:** review this plan, then request modeling. No head CAD or coupon
has been generated in this planning session.
