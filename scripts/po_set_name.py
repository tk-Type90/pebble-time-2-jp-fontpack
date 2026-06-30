#!/usr/bin/env python3
"""Copy a .po, setting the .mo header 'Name:' field (shown as the pack name on the
watch's Settings > Language). Preserves everything else, including translations.

Usage: po_set_name.py NAME IN_PO OUT_PO
"""
import sys

name, src, out = sys.argv[1], sys.argv[2], sys.argv[3]
# A .po header line is a quoted string ending in the literal escape \n, e.g.
#   "Name: Japanese\n"
line = '"Name: %s\\n"' % name

lines = open(src, encoding="utf-8").read().split("\n")
result = []
replaced = False
for ln in lines:
    if ln.startswith('"Name: ') and ln.endswith('"'):
        result.append(line)
        replaced = True
    else:
        result.append(ln)
        if not replaced and ln.startswith('"Language: '):
            result.append(line)
            replaced = True

with open(out, "w", encoding="utf-8") as f:
    f.write("\n".join(result))
