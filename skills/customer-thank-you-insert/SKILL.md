---
name: customer-thank-you-insert
description: Make a branded {BUSINESS_NAME} thank-you insert with a one-time Square Online coupon for a customer's package - find the buyer's orders, pick a code, render the half-letter insert (navy/gold/parchment, goat crest), create the coupon in the Square dashboard, and save the PDF next to the day's shipping labels. Use when the owner says "put an insert in his package", "thank-you letter", "discount code for a repeat buyer", "30% off coupon for <buyer>", or a repeat customer is spotted while shipping.
---

# Customer thank-you insert

## Purpose
Owner, 2026-12-07: a repeat eBay buyer (several purchases) should get "an insert into his package with a 30% off deal at the square site... set up the one time discount code and generate an insert with business branding and a thank you letter", and "this needs to be a skill". The insert brings eBay buyers to the {BUSINESS_SHORT} Square site, where there is no eBay fee. Signed **{SIGNER}**, never the owner's first name (owner, 2026-12-07).

## Steps
1. **Find the buyer and what they bought.** Gmail `from:ebay@ebay.com ("<Full Name>" OR <ebay username>)`: open the "You made the sale" emails and confirm the buyer name in each body (search hits can be other buyers' mail). Note this package's item(s) for the letter. Mention only items you confirmed were theirs.
   [stays manual: candidate feature "repeat buyer spotted at label time" not described to the owner yet]

2. **Pick the code and terms.** Default: `<SURNAME>30`, 30% off the whole order, one use in total, all products, no minimum, no expiry. Ask only if the owner wants something else (expiry, minimum, a different percent).
   [stays manual: owner decision per customer]

3. **Render the insert.** `python3 scripts/make_insert.py --name <First> --code <CODE> [--percent 30] [--items "<item names>"] --out "{REPOS}/{BUSINESS_REPO}/ShippingLabels/<date folder>/thank-you-insert-<first>-<last>.pdf"`. It writes `<file>-preview.png` too: Read the preview and check the layout and words before telling the owner. Signer defaults to {SIGNER}.
   [stays manual: one script call; no feature needed]

4. **Create the coupon in Square.** Square Online coupons (the shop's existing ones) exist only in the Square dashboard; there is no public API for them. In the browser: app.squareup.com dashboard -> Search -> type "coupons" -> "Marketing Coupons" (lands on /dashboard/customers/marketing/coupons) -> Create Coupon. Form: Coupon Name = code; Percentage off -> dropdown "Other Amount" -> Custom Amount 30; Applies to Entire Sale; tick "Limit number of times coupon can be redeemed" (defaults to 1); UNTICK "Set end date" (it is ticked by default with +1 month); description auto-fills. Activate, then confirm the list row shows the code, "Does not expire", Active. The owner signs in; never type credentials. Do not touch the site editor's Publish button.
   [stays manual: Square has no coupon API; owner sign-in]

5. **Report.** The PDF path, the code and its terms, whether the coupon is live in Square, and print advice: half-letter, "actual size" on letter paper.
   [stays manual: the session's report]

## Scripts
- `scripts/make_insert.py` - Pillow only (no reportlab installed). Fonts: URW C059 (Century Schoolbook) from /usr/share/fonts/opentype/urw-base35. Crest cropped from `{BUSINESS_CREST}` (the banner sits beside it). Colours: navy (22,45,110), gold (176,136,52), parchment (247,240,224).

## Learned
- 2026-12-07 (session 4fb6dd9b): first run for a repeat buyer, code <SURNAME>30. Do not claim "painted by hand" in the letter: not every item is {BUSINESS_SHORT}-painted ({CLIENT_SHORT} consignment); the letter says "picked out and packed with care".
- 2026-12-27: first-time buyer: pass `--first-order` (the default letter thanks a repeat buyer); check with a Gmail search for earlier sales first.
- 2026-12-07: sign as {SIGNER}, never the owner's first name (owner). The first draft used the first name and had to be redone.
- 2026-12-07: Square Online's own Coupons button now points to Square Marketing; /dashboard/marketing/coupons is a 404 - use the dashboard search.
- 2026-12-07: the Square dashboard shows a sign-in page in the automation browser; the owner has to sign in before step 4.

## Automated
(none yet)
- 2026-12-15 (session 94ddf622): date folders under ShippingLabels use M-D-YY (12-7-26, 12-15-26); `mkdir -p` it before make_insert.py. Four eBay sales to one buyer within minutes (the counteroffer buyer) is one order: one insert, `--items "four painted <set name> miniatures"`. The built-in letter says "come back to us again and again" (a repeat buyer): when the buyer's earlier purchases are not confirmed, tell the owner and offer a neutral wording rather than printing the claim.
- 2026-12-15 (session 94ddf622): Square coupon form (signed-in tab opens /dashboard/customers/marketing/coupons directly; page takes ~15 s to load): the percent dropdown is a native select, so click it, then `key Down Down Down Return` from 10% lands on "Other Amount"; the Custom Amount box then shows 20%, so triple-click it and type 30. "Applies to" defaults to Entire Sale. Ticking "Limit number of times coupon can be redeemed" shows 1. "Set end date" is ticked by default (+1 month): untick it before Activate. Existing shop coupons to copy the pattern from: CRAVEN30 ("Does not expire").
- 2026-12-27: Square cannot edit a coupon (row menu: Copy Link, Download QR code, Cancel coupon): a new percentage is a new code, and every place the site names the old one changes with it. The QR code download is there for inserts. Owner's new rule for eBay cards: 10% at full price, 5% when the buyer paid below the listed price; a repeat buyer on our own site gets a one-use 10% code.
- 2026-12-27: changing a code the website itself names: Square dashboard > Search > 'Square Online' > Edit site (the /dashboard/online address is a dead page). The editor holds one draft for the whole site and Publish sends ALL of it: compare the draft with the live page first (read `hidden` in the live page's data before calling a switched-off section a difference: a site-wide head script can draw a picture the editor never shows) and put any other difference to the owner before Publish. On the coupon form, type the code last: text typed while the page loads is lost.
- 2026-12-27: the old code sat in four places on the site, not two: a front-page embed block, the footer sign-up form's Confirmation message (Footer > Subscription; it repeats on each page), and on the Contact page a text line plus its own form's confirmation. Before editing, count the old code and percentage in the HTML of the pages listed in sitemap.xml (two at a time: six at once was refused with error 1015), and count again after Publish. Editor text boxes accept the native value setter plus input, change and blur events and then show Autosaved.
- 2026-12-27: pictures carry offers too: the Contact page strip had the percentage drawn into it, which no text search finds. Put the site's own pictures on one contact sheet and look. To swap one: an image section > Replace > My images has a hidden file input (use file_upload), read the new address from the library's thumbnails, close with the X so nothing is replaced, then change the file name in the embed block. Text sections (not embed or form fields) are edited on the preview itself: double-click the word, look, type.
- 2026-12-27: is there older unpublished work in the draft? Compare the draft page data (the editor's own cms pages route, read-only, per page id) with the contentAreas data in the live page's HTML, text by text; only your own changes may differ. Keep copies of the live pages before Publish.
