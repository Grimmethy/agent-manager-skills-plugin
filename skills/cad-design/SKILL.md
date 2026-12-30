---
name: cad-design
description: Design a room layout, rig, machine or housing in CAD (PartCAD) before anything is bought or built - measure the space, draw it to scale, draw the machine as its own file, test that it fits and that it can move, show pictures after each change, then make the parts list and the files for whoever prints it. Use when the owner says "frame it out", "draw it up", "3D image", "use partcad", "will it fit", "design the rig", "digital mock-up", or gives room or part measurements.
parents: [Developer]
---

# CAD design

## Purpose
Owner, 2026-12-29: "I'd like to be able to frame out the full build idea. We can use partcad", and, on this skill, "yes, create the design skill and move the lessons over." The digital model is where mistakes are cheap: the space, the machine and its motion are settled there before money is spent. Deciding whether to use somebody else's CAD project is repo-examination.

## Steps
1. **Collect the space.** Ask for sizes with their two end points (edge to wall, or edge to edge), what stands ABOVE and BELOW the work area, doors and which way they open, and one photo per wall. Write each answer down with its date at once. Add up the widths along each wall against the room size; when they do not fit, say so and ask, never draw around it. [stays manual: only the owner can measure]
2. **Estimate what is missing** from the photos, scaled on an object of known size at the same depth, and check against two sizes that were measured. Each estimate stays marked as a guess in the script and in the report. [stays manual: judgement]
3. **One script holds the sizes** (a list of parts, see Scripts). The package, the pictures and the checks are made from it and never edited by hand. Keep a copy before each change of layout. A private room or client layout stays in a private work folder, never in a public repo. [automated by: cadforge-builder-bom-layout-to-a-3d-file-and-a-collision-report-build123d FF-1]
4. **Room first, machine second, each in its own package.** The room gets simple blocks. The machine gets its real frame, moving parts, load and a hand-off place for the person. [stays manual: design judgement]
5. **Test the fit, then the motion.** `overlaps` and `outside` for the parked pose; then `sweep` the moving parts and the largest load through each stop, the lift, and the travel lane. Report the spare room on each side; say what the load limits are (tallest, widest). Leave real clearance: a face that only touches passes. [automated by: cadforge-builder-bom-layout-to-a-3d-file-and-a-collision-report-build123d FF-5]
6. **Export and check.** `pc export` (recipe under Scripts), then `check_export`: draw and send nothing unless each part is there, exactly, in a fresh export. [automated by: cadforge-builder-bom-layout-to-a-3d-file-and-a-collision-report-build123d FF-4]
7. **Show it after each change.** One 3D picture, and front and top views with sizes for a machine. Look at the picture yourself first: cut-off edges, hidden parts, things that float. Say in plain words how it works, what is still a guess and what is not designed yet. Ask one question. [stays manual: the owner judges the design]
8. **Parts list**, only when the owner is happy with the drawing: bought and printed parts apart, prices with their source, nothing ordered without a yes and the total. Cheapest proof first: the part that shows whether the idea works comes before the expensive one. [stays manual: money]
9. **Files for the printer.** STEP for other CAD programs, 3MF or STL for printing; say which files are only for looking at. [automated by: cadforge-export-for-printing-3mf-stl-step-auto-orientation-print-sheet FF-9]
10. **Measure the real space again** before anyone cuts or prints to a tight size, and name what has to be cleared or taken down. [stays manual: hands]

## Scripts
- `scripts/cad_kit.py`: import it from the size script. `overlaps`, `outside`, `sweep`, `write_package` need only Python; `check_export` and `draw` need numpy and Pillow (`{REPOS}/podforge/.venv/bin/python` has both). The docstring lists the part format.
- Export, inside the package folder: `. $R/env.sh; $R/venv/bin/pc export -t gltf -a :<name>` with `R={REPOS}/_work/repo-exam/partcad` (`-t step` for STEP). env.sh switches telemetry off and gives it a scratch home. Primary node only.
- Worked examples, private: `{MODEL_CACHE}/sgc-work/shop-room-cad` (room) and `photo-rig-cad` (machine, with front and top views in draw.py).

## Learned
- 2026-12-29 (session 6f634cc8): before saying a tool is missing, look in {REPOS}/_work/repo-exam/<tool>: PartCAD from the 12-06 trial still works there. build123d lives in its state folder's sandbox Python, not in the venv. The first load after a reboot took 8 minutes on a busy disk (run it once in the background), then a room of 11 parts exported in 30 s. Run `pc export -t gltf -a :<assembly>` inside the package folder; the export is in metres with Z up, so swap no axes. Check it against the source sizes piece by piece, and have a checker count mismatches instead of printing each one.
- 2026-12-29 (session 6f634cc8): modelling a real room from told measurements: add up the widths along each wall against the room size as soon as they arrive, and ask for a photo when they do not fit. A 13 inch misfit was drawn around twice; a photo showed that length and depth were probably swapped. Two checker traps: a bucket of unmatched parts was counted as a match, and a timed-out export leaves the old file in place (compare file times, refuse to draw on any mismatch).
- 2026-12-29 (session 6f634cc8): estimating sizes from a photo: scale on an object of known size standing on the same shelf front (a file box is about 10 in high), then check against two measured heights in the same picture. Look at what the photo shows ABOVE a planned machine: a wall board nobody mentioned crossed the gantry's path. Draw 3D views with a z-buffer (needs numpy), never by sorting boxes.
- 2026-12-29 (session 6f634cc8): drawing a machine in PartCAD: give it its own package, apart from the room, with one script as the source of sizes. Test the motion, not only the parked pose: sweep the moving parts and the largest load through each stop and along the travel lane, and test them against the fixed parts. Leave real clearance: faces that only touch pass an overlap test. The first run caught the fork hitting the rack floor at all nine bottom slots, which a still picture did not show. Repeated parts share one shape (116 parts, 21 shapes, 30 s export). Draw with a Python that has numpy (podforge's venv). Send a picture plus a STEP file, and say which parts are only placeholders.
- 2026-12-29 (session 6f634cc8): order that worked with the owner: room first, corrected from their measurements and photos, then the machine as its own file, and only then a parts list. Show a picture after each change: the owner corrected the room four times from pictures.
- 2026-12-29 (session 6f634cc8): work out the mechanism before listing parts, because it changes which parts exist. Numbers that changed a design in one sitting: beam sag against the clearance the machine needs (a long light beam sagged more than the fork's play, so the weight moved to a floor track), and the reach of a slide (a stage must keep overlap, so reaching both ways needs a telescope; reaching one way needs one rail).
- 2026-12-29: when a motion test passes at the first try, plant faults (a part too wide, too near, too tall) and require a hit for each before believing it. Test the moving parts against each other and the load against its own arm too.
- 2026-12-29: give each part in the size script the name of its drawing page: the page list then counts itself. List apart: made, bought, assembly, and parts that are needed but not drawn yet.

## Automated
(none yet)
