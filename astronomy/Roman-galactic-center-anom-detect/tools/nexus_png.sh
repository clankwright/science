#!/bin/sh
# Run code on the Nexus that prints B64START...B64END and save the PNG: nexus_png.sh PROFILE OUT.png < code.py
d=$(dirname "$0"); tmp=$(mktemp)
"$d/../.venv/bin/python" "$d/nexus_run.py" --profile "$1" --timeout 2400 ${KERNEL:+--kernel $KERNEL} > "$tmp" 2>&1
"$d/../.venv/bin/python" -c "
import base64,re,sys;s=open(sys.argv[1]).read();m=re.search(r'B64START(.*)B64END',s,re.S)
if m: open(sys.argv[2],'wb').write(base64.b64decode(m.group(1))); print('saved', sys.argv[2])
else: print(s[-2000:])" "$tmp" "$2"
rm -f "$tmp"
