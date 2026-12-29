---
name: after-sale
description: Take a sale from "it sold" to finished - record it, zero the other channel, ship by the date, handle a cancellation, and check the real fees and label cost arrived. Use when the owner says "we made a sale", "something sold", "what needs shipping", "did the fees come in", "buyer wants to cancel", or sale or shipping-label mail arrives.
parents: [shopkeeper]
---

# After the sale

## Purpose
Owner, 2026-12-14: "This seems like something that should be handled by shopkeeper." One place for everything after a marketplace sale. A sale is **not finished** until it is recorded, the other channel shows none, it has shipped, and its real fees and label cost are in inventory.

## Steps
In {REPOS}/inventory-plugin, set `PYTHONPATH=src:{REPOS}/crosslister/src`. Back up `data/inventory.db` before any write.

1. **Record it** (standing order, no asking): `python3 -m inventory sales email --days 3`. [automated by: the Feature Forge entry "A sale shows its real money the moment it happens" FF-10]
2. **Zero the other channel**: `python3 -m inventory actions list`, then `actions approve <id>` and `actions run`, for sale-driven actions only. Any other listing change needs a yes. [automated by: the Feature Forge entry "A sale shows its real money the moment it happens" FF-10]
3. **Ship by the date in the sale mail.** Tell the owner the date first, the items (open pick cards), and whether one buyer's orders can go in one box. The owner buys the label and packs. [stays manual: money and hands]
4. **Cancellation request**: check whether the order is paid and whether inventory shows it sold, put it to the owner, act only on a yes. [stays manual: owner decides]
5. **Check the money arrived**: `python3 <this skill>/scripts/check_sales.py data/inventory.db`. NO FEES means Books or inventory missed the order: go to step 6. NO LABEL is normal until it ships. Say what is missing; never report a sale as finished on estimates. [automated by: the Feature Forge entry "A sale shows its real money the moment it happens" FF-8]
6. **Fill in by hand** (until the two tasks below are merged and live):
   - Back up the ledger folder, then in {REPOS}/books: `./run ebay-api <entity> <orderId>...`, or `.venv/bin/python scripts/backfill_ebay.py <entity> --since <date>`.
   - In inventory-plugin: one file per order, `<tmp>/ebay-order-updated/<orderId>.json` holding only the order id as plain text, then `python3 -m inventory sales event <tmp>/ebay-order-updated`. Only for orders that already have a sale row: for an unknown order it records the sale and approves zeroing.
   - Run step 5 again.
   [automated by: books task adhoc-ebay-listener-reads-only-plain-text-mail-so-no-sale-email-ever-gives-an-order-number-1797304646019 and inventory-plugin task adhoc-sale-event-reads-the-whole-json-pointer-as-the-order-number-so-books-costs-never-reach-inventory-1797304651294]
7. **Repeat buyer**: offer `customer-thank-you-insert`. [stays manual: owner decides per customer]
8. **Report**: ship-by date first, then anything needing a decision, then what is still missing. [stays manual: report]

## Scripts
- `scripts/check_sales.py <inventory.db> [--since date]`: read-only list of sales without fees or label cost, and open pick cards.

## Learned
- 2026-12-14 (session 94ddf622): no eBay sale had reached Books since 10-10 and nothing said so. Three causes: the listener reads only plain-text mail; the sale event reads a JSON file as an order id; the earnings match is never called (task adhoc-apply-ebay-costs-is-never-called-so-no-ebay-sale-is-ever-matched-to-books-earnings-1797304511738).
- 2026-12-14 (session 94ddf622): pick cards stay open after orders ship; seven were stale. When the owner confirms what shipped, close them with `inventory.pick.mark_picked(db, card_id)` (back up the database first).
- 2026-12-27 (Custodes batch terminal): the sale event works on its own now: the mail was recorded, matched to earnings and the zeroing approved within about two minutes; only `actions run` was left. Check the watcher's log before saying nothing is automatic.
- 2026-12-27: shipping label by browser: open https://www.ebay.com/lbr/go?t=<order id>, set ounces and dimensions (owner's usual: 8 oz, 6x4x4 box), read service, ship date, print format (PDF 4x6) and total, then STOP: buying needs the owner's yes with the total, and pressing Buy also accepts the USPS mailing terms. Included coverage is $100: say so when the item sold for more.
- 2026-12-27: the 4x6 label printer is a raw queue: it reads ZPL, not PDF. Not seen by `lsusb` means unplugged or off, not broken. After plugging in: `GAPDETECT`, then one ZPL test label. Turn a PDF into ZPL with pdftoppm at 203 dpi (812 x 1218) and ^GF hex.
- 2026-12-27: Square orders are NOT caught by themselves: run `python3 -m inventory sales square` (fix filed: inventory-plugin ...-it-must-ship-1798433143264). Square label: Orders > the order > Ship items > Create label (6x4x4, 0.5 lb and 4x6 are remembered) > Save shows the total; stop there for the owner's yes. The owner signs in.
- 2026-12-27: label PDFs are kept in the owner's ShippingLabels folder, one folder per shipping day named M-D-YY; move both files there after buying. Draw the PDF at exactly 812 x 1218 (pdftoppm -scale-to-x/-scale-to-y), never resize the picture: resizing blurs the barcode.
- 2026-12-29 (session 6f634cc8): an unmatched sale ("matches no listing") may be a DOUBLE SALE: an older eBay listing without an inventory code can show the same models as a coded item that already sold. Before any label is bought, put the listing's photos beside the photos of every coded item of the same kind, sold ones included, and read the old order's ShippedTime and delivery. Seen with two Tyranid models sold as a pair in October and again singly in December. Then compare the other uncoded listings the same way; taking one down needs the owner's yes. Check the buyer id for earlier orders first: a repeat buyer changes how the message is worded.
- 2026-12-29 (session 6f634cc8): a cancelled, refunded order is recorded by hand until the two tasks filed that day are merged. eBay's RefundAmount is only the SELLER's part; the buyer's refund is that plus the fees eBay gave back (check the finance lines before telling the owner). Back up both files, run `./run ebay-api <entity> <order>`, change the refund entry from Uncategorized to Fees (minus the returned fees) and Income:Sales (the full refund), bean-check, then `sales event` (step 6) and dismiss the unmatched flag with a note.
- 2026-12-29: a display-case photo from the owner is the fastest stock check: compare it with every live listing, and name each model that has two listings but one piece in the case.

## Automated
(none yet)
