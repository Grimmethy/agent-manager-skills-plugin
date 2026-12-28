"""Set one catalog price in a trade-calculator database, only if it still holds the expected old price.
usage: set_price.py DB "Item name" OLD NEW ["Item name" OLD NEW ...]   (backs the database up first)"""
import sqlite3, sys, time, os
path = os.path.expanduser(sys.argv[1]); a = sys.argv[2:]
assert os.path.exists(path) and a and len(a) % 3 == 0
db = sqlite3.connect(path, timeout=20)
bak = f"{path}.bak-prices-{time.strftime('%Y-%m-%d-%H%M%S')}"
b = sqlite3.connect(bak); db.backup(b); assert b.execute("pragma integrity_check").fetchone()[0] == "ok"; b.close()
for name, old, new in zip(a[::3], a[1::3], a[2::3]):
    n = db.execute("update catalog_items set box_price=? where item_name=? and box_price=?", (float(new), name, float(old))).rowcount
    if n != 1: db.rollback(); sys.exit(f"stopped, nothing changed: {name} matched {n} rows")
db.commit()
for name in a[::3]: print(name, db.execute("select box_price from catalog_items where item_name=?", (name,)).fetchall())
