#!/bin/sh
# Copy a local text file to the Nexus: nexus_put.sh PROFILE LOCAL REMOTE
d=$(dirname "$0")
"$d/../.venv/bin/python" -c "import sys; print('open(%r,\"w\").write(%r); print(\"wrote\", %r)' % (sys.argv[2], open(sys.argv[1]).read(), sys.argv[2]))" "$2" "$3" | "$d/../.venv/bin/python" "$d/nexus_run.py" --profile "$1" --timeout 60 ${KERNEL:+--kernel $KERNEL}
