#!/usr/bin/env bash
# Runs one node test file in 4 parallel name shards; fails unless every top-level test ran exactly once and passed.
f=$1; d=$(mktemp -d); export HOME=$d
python3 - "$f" "$d" <<'X' || exit 9
import re,sys
s=open(sys.argv[1]).read(); n=re.findall(r"^test\((['\"`])(.*?)(?<!\\)\1",s,re.M); total=len(re.findall(r"^test\(",s,re.M))
assert total==len(n) and len({t for _,t in n})==total,(total,len(n))
b=[[] for _ in range(4)]
for i,(q,t) in enumerate(n): b[i%4].append("^"+re.sub(r"([.*+?^${}()|\[\]\\/])",r"\\\1",re.sub(r"\\(.)",r"\1",t))+"$")
for i,x in enumerate(b): open(f"{sys.argv[2]}/s{i}","w").write("|".join(x))
open(sys.argv[2]+"/n","w").write(str(total))
X
for i in 0 1 2 3; do (node --test --test-name-pattern="$(cat $d/s$i)" $f > $d/l$i 2>&1; echo $? > $d/r$i) & done; wait
p=$(cat $d/l? | awk '/^# pass /{s+=$3}END{print s+0}'); x=$(cat $d/l? | awk '/^# fail /{s+=$3}END{print s+0}')
grep -hE '^not ok' $d/l? | head; echo "# pass $p"; echo "# fail $x"; echo "expected $(cat $d/n)"
[ "$p" = "$(cat $d/n)" ] && [ "$x" = 0 ] && [ "$(sort -u $d/r?)" = 0 ]
