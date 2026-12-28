"""showcase_price.py [CODE ...] [--apply] : live Square price of showcase pieces against retail x 1.5.
No codes = every in-stock showcase piece. Without --apply it only reads. --apply needs the owner's yes and named codes.
It changes the price of that one variation, nothing else, reads it back, then updates our copy. Run with
PYTHONPATH=src:<crosslister>/src from the inventory-plugin folder."""
import sys, sqlite3, json, datetime
from decimal import Decimal, ROUND_HALF_UP
from inventory.channels import SquareChannel
apply = '--apply' in sys.argv; codes = [a for a in sys.argv[1:] if a != '--apply']
if apply and not codes: sys.exit('--apply needs named codes')
db = sqlite3.connect('data/inventory.db', timeout=30); db.row_factory = sqlite3.Row
rows = db.execute("""select i.id iid,i.code,i.name,i.grade,i.msrp,l.id lid,l.title,l.custom_label,l.external_id,l.price from item i
 left join listing_item x on x.item_id=i.id left join listing l on l.id=x.listing_id and l.state='live' and l.channel_id=(select id from channel where key='square')
 where i.grade='showcase' and i.status='in_stock' order by i.code""").fetchall()
rows = [r for r in rows if (not codes or r['code'] in codes)]
missing = set(codes) - {r['code'] for r in rows}
if missing: print('NOT A SHOWCASE PIECE IN STOCK:', sorted(missing))
ch = SquareChannel(); live = ch.catalog(); wrong = 0
for code in sorted({r['code'] for r in rows}):
    r = next((x for x in rows if x['code'] == code and x['lid']), next(x for x in rows if x['code'] == code))
    if r['msrp'] is None: print(code, 'NO RETAIL PRICE'); continue
    want = int((Decimal(str(r['msrp'])) * 150).quantize(Decimal(1), ROUND_HALF_UP))
    hits = [l for l in live if l.title.split(' - ')[0].strip() == code or (l.sku or '') == code]
    if not hits: print(code, r['name'], 'NOT ON SQUARE'); continue
    if len(hits) > 1: print(code, 'SEVERAL ON SQUARE, look by hand:', [(h.variation, h.price) for h in hits]); wrong += 1; continue
    h = hits[0]; have = None if h.price is None else round(h.price * 100)
    if have is not None and abs(have - want) <= 1: print(code, 'ok', have / 100); continue
    wrong += 1; print(code, r['name'], '| variation', h.variation, '| live', h.price, '| should be', want / 100)
    if not apply: continue
    if r['price'] is not None and have != round(r['price'] * 100): print('   skipped: live price is not the one we have on record', r['price']); continue
    o = ch.client.objects([h.external_id])[0]; d = o['item_variation_data']
    if d.get('location_overrides') and any('price_money' in v for v in d['location_overrides']): print('   skipped: has its own price per location'); continue
    print('   before', json.dumps(d.get('price_money'))); d['price_money'] = {'amount': want, 'currency': 'USD'}; d['pricing_type'] = 'FIXED_PRICING'
    ch.client.upsert(o); got = ch.client.objects([h.external_id])[0]['item_variation_data']['price_money']['amount']
    if got != want: print('   FAILED, Square says', got); continue
    now = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    with db:
        if r['lid']: db.execute('update listing set price=? where id=?', (want / 100, r['lid']))
        db.execute('insert into event(at,actor,item_id,kind,detail) values(?,?,?,?,?)', (now, 'claude', r['iid'], 'item_corrected', f'{code}: Square price {have / 100} -> {want / 100} (showcase, retail x 1.5, owner yes)'))
    wrong -= 1; print('   done, read back', got / 100)
print('wrong now:', wrong)
