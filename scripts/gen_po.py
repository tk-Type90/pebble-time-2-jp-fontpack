#!/usr/bin/env python3
"""Generate lang/ja_JP/tintin.po -- the source for the language pack's `000` .mo slot.

msgids come from PebbleOS's own template (resources/.../lang/tintin.pot, Apache-2.0).
Every msgstr is left empty, so the UI stays English -- exactly like the stock
"Japanese (by Kuro)" pack (whose .mo translates nothing; it only ships the font).

The output is a ready-to-edit template: fill in any strings you want in Japanese
(e.g. with Poedit), then build_pack.sh compiles it with msgfmt into slot `000`.

Usage:
    python scripts/gen_po.py        # writes lang/ja_JP/tintin.po (English template)
"""
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
POT = os.path.join(
    ROOT, "vendor", "PebbleOS", "resources", "normal", "base", "lang", "tintin.pot"
)
OUT = os.path.join(ROOT, "lang", "ja_JP", "tintin.po")

HEADER = (
    'msgid ""\n'
    'msgstr ""\n'
    '"Project-Id-Version: 1\\n"\n'
    '"Language: ja_JP\\n"\n'
    '"Name: Japanese\\n"\n'  # shown as the pack name on the watch; build_pack.sh sets it per font
    '"PO-Revision-Date: \\n"\n'
    '"Last-Translator: \\n"\n'
    '"Language-Team: Japanese\\n"\n'
    '"MIME-Version: 1.0\\n"\n'
    '"Content-Type: text/plain; charset=UTF-8\\n"\n'
    '"Content-Transfer-Encoding: 8bit\\n"\n'
    '"Plural-Forms: nplurals=1; plural=0;\\n"\n\n'
)


def main():
    pot = open(POT, encoding="utf-8").read()
    seen = set()
    body = []
    for raw in re.findall(r'\nmsgid "((?:[^"\\]|\\.)*)"', pot):
        if not raw or raw in seen:
            continue
        seen.add(raw)
        body.append('msgid "%s"\nmsgstr ""\n' % raw)

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(HEADER + "\n".join(body) + "\n")
    print(f"wrote {OUT}: {len(seen)} msgids (untranslated template)")


if __name__ == "__main__":
    main()
