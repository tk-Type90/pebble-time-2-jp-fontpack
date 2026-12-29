# Pebble Time 2 (2026) カスタム言語パック

Pebble Time 2（2026）のカスタム日本語言語パックです。

バンドルされている言語パック (日本語 (Japanese (by Kuro)) V5) で起こる英数字と日本語のベースラインのずれを修正しています。
英数字はPebble標準フォントのまま、日本語フォントを以下のフォントに変更できます。

- BIZ UDPGothic
- M PLUS 1
- Zen Maru Gothic
- Hachi Maru Pop

**太字** にも対応しています。

## ダウンロード

ビルド済みの言語パックは [Releases](https://github.com/harukasan/pebble-time-2-jp-fontpack/releases) ページで**フォントごとの zip** として配布しています。
使いたいフォントの zip をダウンロードして展開し、中の `japanese-<フォント名>-<バージョン>.pbl` をスマホに転送して Pebble(Core) アプリで開くとサイドロードされます。

> [!IMPORTANT]
> PebbleOS **v4.19.1 でベースラインの扱いが変わりました**。ファームウェアのバージョンに合ったリリースを使ってください。
>
> - **v4.19.1 以降**: v1.1.0 以降のリリース
> - v4.18.0 / v4.19.0: v1.0.0
>
> 合わないリリースを入れると日本語が数ピクセル浮き沈みします。

自分でビルドしたい場合は [セットアップ & ビルド](#セットアップ--ビルド) を参照してください。

## 仕組み

PebbleOS のシステムフォントは、英数字（Pebble 標準フォント）を担う base と、日本語などの追加グリフを担う extension から成ります。
言語パックはこの extension を差し替えるもので、日本語フォントだけが追加されます。英数字は Pebble の標準フォントがそのまま使われます。

base と extension のベースラインを揃える方法はファームウェアのバージョンで変わってきました。

- v4.18.0 / v4.19.0 には base と extension のベースラインを**ファームウェアが自動で揃える処理**がありました。標準の日本語言語パック (日本語 (Japanese (by Kuro)) V5) はさらに古いファームウェア向けにフォント側で縦位置をずらしてあるため、このファームでは補正が二重にかかって日本語が沈み、英数字と混在した行ががたがたになります。本パックの v1.0.0 は、ずらしを入れずに生成して自動補正に任せることでこれを修正していました。
- **v4.19.1 でこの自動補正はリバート（削除）**されました。現在のファームウェアはグリフをフォントに記録された縦位置のまま描画します。

そのため v1.1.0 以降は、ファームウェアに頼らず、**base（Raster Gothic）のベースライン位置をフォント生成時にグリフへ焼き込む**方式に変更しています。見た目は v4.18.0〜v4.19.0 + v1.0.0 のときと同じです。

## 実装の要点

- **英数字**: パックに含まれていません。内蔵の base（Raster Gothic）がそのまま使われます。
- **日本語**: かな + 記号 + JIS X 0208（第1+第2水準, 約6,355漢字）。さらに JIS 外の常用記号（丸数字 ①〜㊿、ローマ数字 Ⅰ〜Ⅹ、№ ℡ ㈱、単位 ㎏ ㎡ など）を表示できます。
- **がたつきなし**: 各スロットの base フォントの `max_height`（= 英数字のベースライン位置）にグリフの縦位置を合わせて生成しています。持ち上げ量は **ひらがなのインク下端の最頻値が英数字のベースラインに接地する** ように決めています。日本語の文はかなが主体なので、これで英数字と混在した行が揃って見えます。漢字は接地〜1px 沈み（CJK 組版として自然な位置）に収まります。
- **太字対応**: 太字スロットに各フォントの Bold を入れています。
- **フォールバック**: フォントに無い漢字は **BIZ UDPGothic** で補完し、全パックが JIS第1+第2水準を完全カバーします。
- **翻訳**: デフォルトは**翻訳なし（英語のまま）**です。日本語化したい場合は `lang/ja_JP/tintin.po` を編集してください。

## 構成

```
vendor/
  PebbleOS/                フォントツール (fontgen / pbf / pbpack)
fonts/                     日本語フォント (submodule):
  morisawa-biz-ud-gothic/  BIZ UDPGothic（フォールバックにも使用）
  MPLUS_FONTS/             M PLUS 1
  zen-marugothic/          Zen Maru Gothic
  HachiMaruPop/            Hachi Maru Pop
scripts/
  gen_codepoints.py        収録コードポイント生成
  gen_jp_pbf.py            日本語フォント (.pbf) 生成（--fallback-ttf で欠け字補完）
  gen_po.py                UI 翻訳テンプレ (.po) 生成
  po_set_name.py           .mo の表示名（フォント名）を設定
  pack_pbl.py              スロットを .pbl にパック
  build_pack.sh            ビルド（フォント別 .pbl）
  render_preview.py        実機前のPCプレビュー (PNG)
codepoints/
  jp_codepoints.json       収録コードポイント
lang/ja_JP/
  tintin.po                UI 翻訳ファイル
build/                     生成物 japanese-<slug>.pbl ほか
```

## セットアップ & ビルド

Python 3 と `gettext`（`msgfmt` コマンド）が必要です。

```sh
git submodule update --init --recursive
python3 -m venv .venv && . .venv/bin/activate
pip install freetype-py Pillow

bash scripts/build_pack.sh                 # 全フォントをビルド → build/japanese-<slug>-<バージョン>.pbl
bash scripts/build_pack.sh mplus           # 1フォントだけビルド
python scripts/render_preview.py mplus     # 実機前にPCで見た目を確認 → build/preview-mplus.png
```

生成した `build/japanese-<slug>-<バージョン>.pbl` をスマホに転送し、Pebble(Core) アプリで開くと
サイドロードされます。Settings > Language の表示名はフォント名になります。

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
