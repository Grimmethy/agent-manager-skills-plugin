"""finish.py CODE MINIS PRICE KIT NOTE : showcase, count, retail and note for a photographed piece, with a linked event. PRICE - means no price known.
The database is $INVENTORY_DB, else inventory-plugin/data/inventory.db under this machine's repos folder (skill-config)."""
import os,sqlite3,subprocess,sys,datetime
def cfg(name):
    """A machine value from skill-config (principle P-22); empty when this machine has none."""
    try: return subprocess.run([os.path.expanduser("~/.local/bin/skill-config"), "get", name], capture_output=True, text=True, timeout=20).stdout.strip()
    except OSError: return ""
c,n,p,kit,note=sys.argv[1:6]; db=sqlite3.connect('file:'+(os.environ.get('INVENTORY_DB') or cfg('REPOS')+'/inventory-plugin/data/inventory.db')+'?mode=rw',uri=True,timeout=30)
now=datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'); r=db.execute('select id,grade,msrp from item where code=?',(c,)).fetchone(); assert r,c
with db:
    db.execute("update item set grade='showcase',mini_count=?,mini_count_source='manual',msrp=?,msrp_source=?,notes=?,updated_at=? where id=?",(int(n),None if p=='-' else float(p),None if p=='-' else f'manual:warhammer.com {now[:10]} ({kit})',note,now,r[0]))
    db.execute("insert into event(at,actor,item_id,kind,detail) values(?,?,?,?,?)",(now,'claude',r[0],'item_corrected',f'{c}: grade {r[1]} -> showcase, msrp {r[2]} -> {p}, {n} models and note set at re-photographing'))
print(db.execute('select code,name,grade,mini_count,msrp,quantity,notes from item where id=?',(r[0],)).fetchone(),'photos',db.execute('select count(*) from item_photo where item_id=?',(r[0],)).fetchone()[0],'open flags',db.execute("select kind,detail from flag where item_id=? and status='open'",(r[0],)).fetchall())
