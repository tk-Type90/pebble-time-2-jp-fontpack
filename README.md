# Pebble Time 2 (2026) カスタム言語パック

Pebble Time 2（2026）のカスタム日本語言語パックです。

バンドルされている言語パック (日本語 (Japanese (by Kuro)) V5) で起こる英数字と日本語のベースラインのずれを修正しています。
英数字フォントはPebble標準フォント、日本語フォントにはBIZ UDPGothicを使用しています。

## 仕組み

PebbleOS のシステムフォントは、英数字（Pebble 標準フォント）を担う base と、日本語などの追加グリフを担う extension から成ります。
言語パックはこの extension を差し替えるもので、日本語フォントだけが追加され、ベースラインは自動で調整されます。

標準の日本語言語パック (日本語 (Japanese (by Kuro)) V5) は、ベースライン自動補正が無かった旧ファームウェア向けに日本語フォント側で縦位置をずらしています。そのため新しいCoreのファームウェアの補正が二重にかかり日本語が沈み、英数字と混在した行ががたがたになってしまいます。

この実装では、日本語フォントを余計なずらしを入れずに生成するだけで、ファームウェアの自動補正に任せるようになっています。英数字はPebbleの標準フォントがそのまま使われます。

## 実装の要点

- **英数字**: パックに含まれていません。内蔵の base（Raster Gothic）がそのまま使われます。
- **日本語**: BIZ UDPGothic を使います。各スロットを `baseline = max_height`（heightoffset 無し）で生成します。
- **収録**: かな + 記号 + JIS X 0208（第1+第2水準, 約6,355漢字）。さらに JIS 外の常用記号（丸数字 ①〜㊿、ローマ数字 Ⅰ〜Ⅹ、№ ℡ ㈱、単位 ㎏ ㎡ など）も追加。すべて BMP なので `codepoint_bytes=2` です。
- **翻訳**: デフォルトは**翻訳なし（英語のまま）**です。日本語化したい場合は、`lang/ja_JP/tintin.po` を編集してください。

## 構成

```
vendor/                    依存モジュール:
  PebbleOS/                PebbleOS
  morisawa-biz-ud-gothic/  BIZ UDPGothic
scripts/                   スクリプト:
  gen_codepoints.py        収録コードポイント生成
  gen_jp_pbf.py            日本語フォント (.pbf) 生成
  gen_po.py                UI 翻訳テンプレ (.po) 生成
  pack_pbl.py              スロットを .pbl にパック
  build_pack.sh            ビルドスクリプト
codepoints/
  jp_codepoints.json       収録コードポイント
lang/ja_JP/
  tintin.po                UI 翻訳ファイル
build/                     ビルドディレクトリ
```

## セットアップ & ビルド

Python 3 と `gettext`（`msgfmt` コマンド）が必要です。

```sh
git submodule update --init --recursive
python3 -m venv .venv && . .venv/bin/activate
pip install freetype-py Pillow

bash scripts/build_pack.sh
# -> build/japanese-custom.pbl
```

生成した `build/japanese-custom.pbl` をスマホに転送し、Pebble(Core) アプリで開くと
ロードされます。

## ライセンス

Copyright 2026 Shunsuke Michii.

Licensed under the Apache License, Version 2.0 (the "License");
you may not use this file except in compliance with the License.
You may obtain a copy of the License at

   http://www.apache.org/licenses/LICENSE-2.0

Unless required by applicable law or agreed to in writing, software
distributed under the License is distributed on an "AS IS" BASIS,
WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
See the License for the specific language governing permissions and
limitations under the License.

全文と依存コンポーネントの表記は [`LICENSE.md`](LICENSE.md) を参照してください。

## References

- [elliottback/PebbleTimeJapaneseLanguagePack](https://github.com/elliottback/PebbleTimeJapaneseLanguagePack)
- [TKB1984/pebble-japanese-custom-font](https://github.com/TKB1984/pebble-japanese-custom-font)
- [polyfusia/pebble-japanese-custom-font](https://github.com/polyfusia/pebble-japanese-custom-font)
