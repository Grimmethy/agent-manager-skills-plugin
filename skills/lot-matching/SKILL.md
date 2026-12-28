---
name: lot-matching
parents: [Shopkeeper]
description: Match loose inventory items (an item with no cost basis, a never-inventoried item that just sold, an 'unmatched_sale' flag) to the purchase lot they came from - find candidate lots in Books and the eBay purchase history, confirm by title, date, condition (NIB vs used army) and the order photo, then link through the inventory's own Purchases screen or routes so the cost basis is allocated, and record what was decided. Use when the owner says "match this to a lot", "find the lot these came from", "which purchase did X come from", "link loose items to lots", "this item has no cost", or an item/sale shows no cost basis or an unmatched_sale flag.
---

# Lot matching

## Purpose
Owner, 2026-12-07: "The genestealers were new in box. Genestealers belong to {BUSINESS_SHORT} and we should find an ebay lot that matches them." then "Do we have a skill yet for matching loose items to lots?" Every inventory item should carry a cost basis from the purchase that brought it in, so a sale shows its real profit (Feature Forge entry a-sale-shows-its-real-money-...). Lots are eBay orders and Books purchases (`finance._all_lots`); the inventory pools an army's used lots over that army's items by MSRP (`src/inventory/lot_matching.py`, verdict fits / cost_exceeds_value / no_items / no_value). New-in-box items usually come from a specific small order, not a used army lot.

## Steps
1. **Know the item.** Read it: code, name, grade (boxed = new in box, showcase = loose/painted), owner ({BUSINESS_SHORT} vs {CLIENT_SHORT}: {CLIENT_SHORT} items are the client's and are never linked to our lots), msrp, cost_basis, existing `purchase_link` rows. If it is a sale with no item (flag kind `unmatched_sale`), the item may need adding first (step 6).
   [automated by: inventory-plugin friction ...-1796708920280 (items add / sales link CLI + Inventory tab buttons)]

2. **List candidate lots.** `PYTHONPATH=src python3` in {REPOS}/inventory-plugin: `finance._all_lots(connect())` gives lot_key, date, title, amount, class, entity, army, status, note; search titles for the item's name, faction and words like NIB, new, sealed, box. Note how many items each lot is already linked to (`purchase_link` by book_id) and the lot's army.
   [automated by: none yet - file a Feature Forge item on the sale entry: "unmatched items get ranked lot suggestions on the Inventory tab" when this skill is used a second time]

3. **Confirm against the order itself.** Open the owner's eBay purchase history in the real browser (read-only): `https://www.ebay.com/mye/myebay/purchase`, search box -> Search (the `?q=` URL fills the box but does not run it). Zoom the order photo: sealed/shrink-wrapped boxes vs a painted army tells NIB from used. Public listing pages refuse scripted fetches (403); the signed-in browser shows them. A lot whose photo does not show the item is not the match.
   [stays manual: reading an order photo is judgement]

4. **Pick the link, by the lot's shape.**
   - The lot is an army pool (already linked to many items of the same army): add the item to that lot's list so the pool stays whole (link with the existing codes + the new code; `link_book_purchase` REPLACES the lot's links with the list you give). If the item has no MSRP, set it from a sibling item first (allocation is by MSRP; no MSRP = share of ~1).
   - The lot is unlinked and the army fits: prefer the pool tool (`/api/purchases/suggestions`, then apply for that army) over hand links.
   - The lot bought only a few specific boxes: link it to exactly those items.
   - No lot matches: say so; leave the item without cost basis and add a lot note, never invent an amount.
   [stays manual: the choice between pool and specific link is judgement; ask the owner only when two lots fit equally]

5. **Link through the UI first.** Inventory tab (dashboard main port, phone layout) -> Purchases: link/unlink/note use `/api/purchases/link`, `/unlink`, `/note`, `/suggestions/apply`. If the screen cannot do the step, call the same function or route, say so in the report, and file the gap (friction-report skill). Back up `data/inventory.db` to {WORK}/ before any write.
   [automated by: inventory-plugin friction ...-1796708920280]

6. **Item missing entirely.** Add it (code, name, grade, owner, mini_count, msrp, source_ref `manual:...`, notes saying why), link the sale (`sale_item`), log `item_added` / `item_sold` events, resolve the flag. Today only by a Python session (no CLI/UI): that is the workaround to report.
   [automated by: inventory-plugin friction ...-1796708920280]

7. **Record and report.** Log an event (`purchase_linked` comes from link_book_purchase), add a line to {WORK}/loop/STATE.md, and report: the lot (order number, date, amount, why it matches, the photo), the item's new cost basis, backup path, any workaround used.
   [stays manual: the session report]

## Scripts
(none yet; the inventory's own functions do the work: `finance._all_lots`, `finance.link_book_purchase`, `finance.unlink_book_purchase`, `finance.set_lot_note`, `lot_matching.suggestions` / `apply_army` / `apply_all`.)

## Learned
- 2026-12-07 (session 5a0da114): first run, GWGS-PREINV-001 (8 Genestealers, new in box, {BUSINESS_SHORT}, sold on eBay 2026-12-06 as order <order>). The "Variety of Brand NIB" lot (<order>) looked likely by title but its photo showed Kill Team Sanctifiers and a Raven Guard Combat Patrol: not it. The match was <order> "Warhammer 40k Genestealer/Tyranid Lot" (<amount>, Jul 2025, three sealed boxes in the photo), already pooled over 29 Tyranid items; relinked with the 29 + 1214 after setting msrp 60 (same as GW40KTXSC-013): share <amount>. Pooling makes NIB items look nearly free; if the owner wants per-box cost, the order has to leave the pool (ask).
- 2026-12-07: the inventory DB requires `grade` (boxed/showcase) on items; owners are {BUSINESS_SHORT} (1) and {CLIENT_SHORT} (2, pass-through).
- 2026-12-07: I linked through Python before checking the Inventory tab's Purchases screen. Check the screen first next time (step 5).
- 2026-12-28 (session 6f634cc8): re-spreading an army pool after new pieces are found: back up the database, read each lot's current codes from `purchase_link`, call `finance.link_book_purchase(db, lot_key, old_codes + new_codes)` for every lot of that army, then refresh the needs-work text with `finance.mark_needs_work`. An item with no MSRP gets about $1 of cost, so price those first or say how many there are; items priced after the last spread are wrong until it is run again. Cost on sold items changes too: say which.
- 2026-12-28 (session 6f634cc8): compare cost with MSRP over the LINKED items only (an `out` item with an MSRP made the gap look smaller, 1.06x against the real 1.08x). Pieces that came in a trade have no eBay lot: do not look for one.

## Automated
(none yet)
