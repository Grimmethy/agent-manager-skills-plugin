# Picks

Proposed by the practice terminal; the owner's answers of 2026-12-25 are listed below the table. Depth says how far each was read.

| Date | Feature, item | Looked at | Pick | Why | Depth | Used? |
|---|---|---|---|---|---|---|
| 2026-12-25 | session host, FF-5 (one process per chat) | 34 | DrZlo13/HQC | Rust, same stream-json protocol, picks the session id at launch | source read | in the plan and the draft (id chosen before launch); in review, not merged |
| 2026-12-25 | session host, FF-6 (interrupt, resume) | 34 | DrZlo13/HQC | interrupt request and resume launch are in the same two files | source read | open |
| 2026-12-25 | session host, FF-7 (permission requests) | 34 | DrZlo13/HQC | its protocol notes give request, allow and deny messages | source read | open |
| 2026-12-25 | every terminal as a multi-chat, FF-1 to FF-9 | 9 | none | whole applications; the items join parts of our own chat plugin | descriptions and facts | - |
| 2026-12-25 | profession cloud lanes, FF-1 | 12 | none | share the word lane; most are plug-ins for other programs | descriptions and facts | - |
| 2026-12-25 | dev manager on small models, FF-8 to FF-13 | 2 | none | both are our own repos | descriptions and facts | - |
| 2026-12-25 | hexgrid, FF-1 | 0 usable | hexx (found by hand on crates.io) | distance, rings, offsets, paths, sight, parent and child hexes exist | API list read | owner's call: new dependency |

## Owner's answers, 2026-12-25
- Agreed, HQC is right: session host FF-5, FF-6, FF-7.
- Agreed, none fits: dev manager on small models, FF-8 to FF-13 (our own repos are never an outside find).
- NOT agreed, "something should fit": every terminal as a multi-chat, and profession cloud lanes. Both had been judged from descriptions only. Not test cases until looked at again in the code.
- Open: hexgrid and hexx. The owner wanted the licence explained and proof that it does not break the grid.

## hexx 0.26.0 (63b5bb9, Apache-2.0) against the Elementals formulas, run 2026-12-25
- Same answers: offset conversion and neighbours (40,000 tiles), distance (1,000,000 pairs), radius sets 0 to 20, cheapest path (207 random maps), parent and child tiles. Tile under a point: same on a 20x20 map; 14 of 1,000,000 differ at 200x200, all within 0.0001 of a border (32 bit floats).
- Does not fit as is: field_of_movement charges one extra for each tile (budget 3, cost 1 reaches 7 tiles, not 37); range_fov missed 38 of 2,092 tiles a direct line reaches and gives its tiles in a changing order; 316 of 411,927 sight lines are one way only. From reading: a_star has no map limit of its own and gives no total cost.
- Not there: influence radius, wasm and Godot wrappers. Needs std and glam. Frequent breaking releases, one main author.
- 2026-12-28 Cletus phone page (chat plugin): paseo and happy (send once, outbox, paging), omnara (tree row), idiomorph (depend after the check), claude-agent-sdk-python (get_context_usage), context-lens (plain names); HAPI ideas only (AGPL). None for editing a context. Used: not yet known.
- 2026-12-28 Phone app: mirza (microphone, Rust build), uniffi-rs (depend after the check), odin-android (swipe, backup way in only). None found for reading another app's link. Used: not yet known.
