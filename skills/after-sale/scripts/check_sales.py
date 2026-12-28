#!/usr/bin/env python3
"""List eBay sales that still lack Books fees or a label cost, and open pick cards. Read-only.
Usage: check_sales.py <inventory.db> [--since YYYY-MM-DD]"""
import argparse, sqlite3, pathlib
a = argparse.ArgumentParser(description=__doc__)
a.add_argument("db")
a.add_argument("--since", default="2026-10-11")
x = a.parse_args()
c = sqlite3.connect(f"file:{pathlib.Path(x.db).resolve()}?mode=ro", uri=True)
rows = c.execute("""select s.channel_order_id, substr(s.sold_at,1,10),
  exists(select 1 from sale_cost k where k.sale_id=s.id and k.source='books' and k.kind='marketplace_fee'),
  exists(select 1 from sale_cost k where k.sale_id=s.id and k.source='books' and k.kind='shipping_label')
  from sale s where s.channel_id=(select id from channel where key='ebay') and s.sold_at>=? order by s.sold_at""", (x.since,)).fetchall()
no_fee = [r for r in rows if not r[2]]
no_label = [r for r in rows if not r[3]]
print(f"sales since {x.since}: {len(rows)}")
for name, group in (("NO FEES", no_fee), ("NO LABEL", no_label)):
    print(f"{name}: {len(group)}")
    for r in group:
        print(f"  {r[0]}  sold {r[1]}")
picks = c.execute("select item_code, owner, substr(created_at,1,10) from pick_card where state='open' order by created_at").fetchall()
print(f"OPEN PICK CARDS: {len(picks)}")
for p in picks:
    print(f"  {p[0]}  owner {p[1]}  since {p[2]}")
