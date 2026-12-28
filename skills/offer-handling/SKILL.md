---
name: offer-handling
description: Answer a buyer's offer on a marketplace listing (accept, counter or decline) with the numbers the owner decides on. Use when the owner says "talk about ebay", "we have an offer", "counter that", or offer mail arrives.
parents: [shopkeeper]
---

# Offer handling

## Purpose
Put one short decision in front of the owner, with the price compared every way that matters, before the offer expires. The answer is the owner's; nothing is sent without a yes.

## Steps
1. **Find every open offer and its deadline.** Search mail for offer messages from the marketplace; one buyer often sends several at once. Say how long is left. [automated by: none filed yet]
2. **Gather the numbers** from the inventory database (read-only) and the listing: asking price, offer, in-shop price, **retail (MSRP) price** (owner asked for this comparison), models per listing, marketplace fee (channel table), consignment split (owner table). A stored MSRP marked `derived:...` was computed from the shop price, not looked up: check the maker's price. Confirm model counts from the listing photos or labels. [automated by: none filed yet]
3. **Show a small table** that fits a phone: price per unit, percent of retail, after fee, margin over retail; say shipping and any ad fee are not included, and whose share is split. [automated by: none filed yet]
4. **Recommend one answer.** First case (2026-12-14): offer at half the asking price; countering at the in-shop price (1.5 x retail) was accepted by the owner. Say that countering replaces the buyer's offer. Ask one question naming the price and the listings. [stays manual: price is the owner's decision]
5. **Send it in the owner's browser** after the yes: `https://www.ebay.com/ulk/showOffers/<item id>` > Make a counteroffer > price > Review > Submit, no message unless the owner wrote one. Check the Summary page shows the price for each listing. [claude-only: Chrome extension; fallback: the owner does it in the eBay app] [automated by: none filed yet]
6. **Report** what was sent, when it expires, and what happens next. An accepted offer is a sale: follow email-handling step 4 (record it, zero the other channel). [stays manual: report]

## Scripts
None.

## Learned
- 2026-12-14 (session 94ddf622): a counteroffer gave the buyer 4 days, while the buyer's own offer ran 23 hours. The offer page says "Promoted Listings ad" when an ad fee may apply. Offer mail stays unread and reminders repeat, so check the offer page before saying an offer is still open.
- 2026-12-26 (session d4bec1d1): three offers at half the asking price; the owner countered above the suggested in-shop price, so show the in-shop price as the floor, not the answer. eBay may ask for a robot check and sign-in: open the offer page and ask the owner to do only that, then continue. The form says the counter runs out with the buyer's offer, but the Summary page showed 3 d 23 h. Element refs change per page: find the button again for each listing. The system version is Feature Forge entry answer-ebay-offers-from-the-phone-accept-counter-or-decline-with-one-tap.
