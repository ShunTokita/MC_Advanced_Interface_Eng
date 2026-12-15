# 界面制御学特論 講義のまとめと用語集（Web 資料）

1つのページで複数の回を切り替えて読む。回の一覧は `src/site.yaml`。

## 構成
- `src/site.yaml` サイトの題名、回の一覧（タブの順）、ツールの URL
- `src/lectures/<回>/toc.yaml` その回の目次（スライド番号と見出し）。このファイルが無い回は「準備中」のタブになる
- `src/lectures/<回>/sections/sNN.md` スライドごとの本文
- `src/terms.yaml`・`src/terms_add.yaml` 全回共通の用語集
  - `sec: [5, 48]` は最初の回のスライド番号。複数の回にまたがる語は `sec: {structure: [5], gbe: [3, 7]}`
  - `kind: A` は全回共通。回ごとに変えるときは `kind: {structure: B, gbe: A}`
- `src/refs.yaml` 文献（DOI または Google Scholar の検索語）
- `src/manifest.webmanifest` ホーム画面に追加したときの名前とアイコン
- `img/` ページ内に載せる図（自作、ツールの画面）
- `icons/` タブ用とホーム画面用のアイコン（mk.py・mk3.py は作図スクリプト）
- 公開用の出力はリポジトリの `lecture/` に書き出す（GitHub Pages で配信）

回の id は structure（粒界の構造と性質）、gbe（粒界工学）、joining（異材接合）。

## URL
- `…/lecture/#structure/s21` 回とスライド番号で節を開く（旧形式の `#s21` は最初の回として開く）
- `…/lecture/#gbe` その回を開く、`#t-csl` 用語、`#map` 用語マップ

## ビルド
    npm install          # KaTeX（数式をビルド時に MathML へ変換）
    pip install pyyaml pillow
    python3 build.py     # ../lecture/ を作り直し、不足している用語・文献・図・節を報告する

## 本文の書き方
- 数式：`$...$`（行内）、`::math` の次の行から1行1式（LaTeX）
- 文献：`{{refkey}}`、同じ回の節へのリンク：`[[#s21|表示文字]]`、他の回の節：`[[#gbe/s05|表示文字]]`、用語へのリンク：`[[termid|表示文字]]`
- 図：`::img ファイル名 | キャプション | 出典`、論文の図へのリンク：`::figlink refkey | Fig. 番号 | 説明`
- 表：`::table | 注記` の後に `|` 区切りの行、ツール：`::tool T1`
- 用語は別名を含めて本文中で自動的にリンクされる（見出しを除く）
