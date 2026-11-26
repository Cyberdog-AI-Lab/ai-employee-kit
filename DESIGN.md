---
name: AI社員の仕事案内 v004
description: 公共図書館の案内表示を手がかりにした、迷わない仕事案内。
colors:
  ink: '#153e4b'
  muted: '#4c626a'
  paper: '#f7f6f0'
  white: '#fff'
  line: '#bdcbc6'
  accent: '#b84624'
  tint: '#e7ece7'
  focus: '#9b3d1f'
  state-bg: '#f4e5c4'
  state-ink: '#644b16'
typography:
  display:
    fontFamily: WorkGuide, "Hiragino Kaku Gothic ProN", sans-serif
    fontSize: clamp(1.7rem,3.2vw,2.7rem)
    fontWeight: 720
    lineHeight: 1.5
    letterSpacing: -.025em
  headline:
    fontFamily: WorkGuide, "Hiragino Kaku Gothic ProN", sans-serif
    fontSize: clamp(1.4rem,2.15vw,1.82rem)
    fontWeight: 710
    lineHeight: 1.5
    letterSpacing: -.025em
  body:
    fontFamily: WorkGuide, "Hiragino Kaku Gothic ProN", sans-serif
    fontSize: 1rem
    fontWeight: 400
    lineHeight: 1.8
  action:
    fontFamily: WorkGuide, "Hiragino Kaku Gothic ProN", sans-serif
    fontSize: 1rem
    fontWeight: 550
    lineHeight: 1.8
  job-label:
    fontFamily: WorkGuide, "Hiragino Kaku Gothic ProN", sans-serif
    fontSize: 1.12rem
    fontWeight: 650
    lineHeight: 1.8
  caption:
    fontFamily: WorkGuide, "Hiragino Kaku Gothic ProN", sans-serif
    fontSize: .82rem
    fontWeight: 400
    lineHeight: 1.8
  source:
    fontFamily: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace
    fontSize: .85rem
    fontWeight: 400
    lineHeight: 1.9
rounded:
  control: 3px
  action: 4px
spacing:
  gap-14: 14px
  inset-18: 18px
  inset-20: 20px
  inset-22: 22px
  gap-24: 24px
  gap-30: 30px
  inset-32: 32px
  pair-gap: 64px
components:
  button-primary:
    backgroundColor: '{colors.ink}'
    textColor: '{colors.white}'
    typography: '{typography.action}'
    rounded: '{rounded.action}'
    padding: 15px 23px
  button-text:
    textColor: '{colors.ink}'
    padding: 6px 0
  button-quiet:
    textColor: '{colors.ink}'
    rounded: '{rounded.control}'
    padding: 9px 13px
  job-choice:
    backgroundColor: '{colors.tint}'
    textColor: '{colors.ink}'
    typography: '{typography.job-label}'
    padding: 18px 30px
  job-choice-selected:
    backgroundColor: '{colors.accent}'
    textColor: '{colors.white}'
    typography: '{typography.job-label}'
    padding: 18px 30px
  input-search:
    backgroundColor: '{colors.white}'
    textColor: '{colors.ink}'
    rounded: '{rounded.control}'
    padding: 10px 12px
  file-choice:
    textColor: '{colors.ink}'
    padding: 13px 10px
    width: 100%
  state-note:
    backgroundColor: '{colors.state-bg}'
    textColor: '{colors.state-ink}'
    padding: 7px 12px
  result-panel:
    backgroundColor: '{colors.tint}'
    textColor: '{colors.ink}'
    padding: 30px 34px 26px
  mode-choice-selected:
    backgroundColor: '{colors.ink}'
    textColor: '{colors.white}'
    rounded: '{rounded.control}'
    padding: 9px 12px
  flow-step:
    textColor: '{colors.ink}'
    padding: 19px 0 14px
---

# Design System: AI社員の仕事案内 v004

以下は11月5日時点の画面の記録。11月20日改訂のダッシュボードは、3件の仕事選択と、概要から成果までを縦に読む本文で構成する。資料と会話の詳細は本文内で展開する。[現行の閲覧手順](dashboard/README.md)

## Overview

**Creative North Star: "迷わない仕事案内"**

「迷わない仕事案内」は、公共図書館の案内表示を手がかりに、仕事を普通の日本語で読み分けられる視覚体系である。ITに不慣れな担当者に向けて、明快な和文ゴシック、濃い案内帯、直線的な整列、十分な余白を使う。libraryとして選択されたcode-ledのOperate画面を、完成したコードから記録した。

紙面色と淡い補助面を土台に、赤茶は選択と小さな強調へ置く。段差は罫線と色面で表し、装飾的な紙質や棚を作らない。架空の実演、保留、確認待ち、人の検収未実施という状態は、色とともに読める文で残す。

**Key Characteristics:**

- 深い青緑の案内帯と、赤茶の選択表示。
- 和文ゴシックと読みやすい行間。
- 平坦な色面、細い罫線、小さな操作部の角丸。
- 狭い画面でも状態説明と原文への入口を保つ。

この文書のfrontmatterと部品見本は、主案内画面の現行実装を正本とする。数値は `dashboard/styles.css` からの抽出名であり、未実装のCSS変数を追加する契約ではない。3つの成果画面は同じ世界観を継承するが、本文書体、罫線、状態色、操作色、余白、ブレークポイントをそれぞれのnative rendererに持つ。以下で適用範囲を分ける。

確認元は [主画面CSS](dashboard/styles.css)、[HTML](dashboard/index.html)、[動作](dashboard/app.js)、各社員の同梱成果CSS／HTML。業務の数値・出所・回答状態はこの文書化で変更していない。3件の `sample.json` の `human_acceptance` はfalseのまま。仕上げのship判定は記録された3指摘の解消範囲に限られ、包括的な人の承認ではない。

## Colors

深い青緑、明るい紙面、赤茶、淡い青緑で、静かな案内と明確な選択を作る。

### Primary

- **案内のインク** (`ink`): 主案内帯、本文、主操作の地色。
- **選択の赤茶** (`accent`): 仕事の選択状態、成果面上辺の細線、文字リンクのhover。
- **焦点の赤茶** (`focus`): 主画面のキーボードフォーカス。濃いヘッダー内では明るい別色を使う。

### Neutral

- **明るい紙面** (`paper`): ページ全体の背景。
- **白い閲覧面** (`white`): 原文・レポートの閲覧領域と入力欄。
- **補助の青緑** (`tint`): 成果のまとめ、仕事選択の未選択面、資料一覧。
- **説明の青灰** (`muted`): 補足、パス、検収状態などの本文より一段静かな文字。
- **仕切りの灰緑** (`line`): 情報行と閲覧領域の境界。
- **保留の淡黄／褐色** (`state-bg` / `state-ink`): 主画面の状態文と注意表示。完了を示す色ではない。

### Named Rules

**The 色と文の併記 Rule.** 保留や確認待ちは色だけで示さず、現在の状態を文として表示する。

成果3件はインク、紙面、赤茶、補助面を共有する。罫線はsales `#c2ccc8`、minutes `#bdc9c7`、reconciliation `#c8cdca`、保留面はsales／reconciliation `#f5e9be`、minutes `#f7e8d6`。これらを主画面の `line` や `state-bg` と同じ値として記録しない。実装に色階調の尺度はないため、sidecarに合成したtonal rampは収録しない。

## Typography

**Display Font:** 主画面のWorkGuide（同梱Noto Sans JPのCSS登録名）。fallbackはfrontmatterの通り。
**Body Font:** 主画面は同じWorkGuide。
**Label/Mono Font:** ラベルは本文と同系統。原文ソースはfrontmatterの `source`。

**Character:** 見出しと本文を明快な日本語ゴシックでつなぐ。太さ、大きさ、余白の差で読み順を示し、短いラベルを飾りとして増やさない。主画面の基本サイズは（17px）、最狭幅では（16px）。投影表示ではそれぞれ（20px／19px）になる。

### Hierarchy

- **Display** (`display`): 主案内のh1。可変サイズはfrontmatterの通り。760px以下で（1.9rem）、420px以下で（1.8rem）。記録を探索中のh1は別指定（1.7rem）。
- **Headline** (`headline`): 仕事説明と成果まとめの見出し。760px以下では（1.55rem）。
- **Body** (`body`): 通常の説明。仕事の説明は最大（65ch）、補足は（75ch）。引用会話とMarkdown本文の行間は（1.95）。
- **Action / Job label** (`action` / `job-label`): 主操作と仕事の選択。大小と太さは用途別に使い分ける。
- **Caption / Source** (`caption` / `source`): 実演・検収の補足と、原文ソース。数値は主画面の `tabular-nums` を継承する。

### Named Rules

**The 和文見出し Rule.** 表示見出しには同梱のNoto Sans JPを使い、意味の切れ目と読み順を保つ。原文表示の等幅書体は別用途として扱う。

成果の表示書体は各rendererにdata URLで埋め込まれている。salesはh1–h3・ブランド・質問見出し・詳細見出し、minutesはh1–h6・ブランド、reconciliationはh1–h3へNoto Sans JPを適用する。本文は各成果でHiragino／Yu Gothic／Meiryo等のplatform stackを維持しており、主画面の全体適用と同一ではない。

成果h1はsales／minutes（2.875rem）、reconciliation（46px）。小画面は概ね（32px相当）。line-heightはsales（1.4、最狭幅1.45）、minutes（1.5）、reconciliation（1.45）。reconciliationの見出しは意味単位のinline-blockで折り返す。残存差として同成果の案内帯 `strong` はplatform書体であり、将来の表示書体の規則には採用しない。この文書化では修正していない。

## Layout

主画面は中央配置、最大幅（1440px）、左右余白（60px）。1600px以上では最大幅（1510px）と対の間隔（80px）を使う。主案内の依頼・成果の対は（1 : 1.25）、通常の間隔は `pair-gap`。これは今回の主案内に実装された構成であり、すべての画面へ二列を強制するものではない。

1100px以下で左右余白（32px）と列間（35px）に縮め、実演表示はヘッダー内の独立行に残す。760px以下で左右余白（22px）、主要な対を一列へ、4工程を二列へ移す。420px以下で左右余白は（18px）、主操作は横幅いっぱいになる。仕事の選択肢は折り返す。ブレークポイントの用途はsidecarに記録する。

記録を探す領域は資料一覧（260px）と本文の二列、1100px以下で一覧（220px）、760px以下で一列。幅のある表は領域内で横スクロールする。原文・Markdownは読み取り領域に高さ制限を持ち、文書全体の幅を押し広げない。余白はfrontmatterに収録した実測の複数段を使い、未実装の一定倍率スケールは設けない。

成果の独自寸法: salesは最大幅（1220px）、左右合計（80px）を差し引くcontainerと（950px／640px）の切替。minutesはmain最大幅（1280px）、通常padding（40px 40px 64px）、切替（850px／560px）。reconciliationは最大幅（1400px）、通常padding（38px 60px 72px）、切替（1000px／700px）。表と操作の密度に合わせた差であり、主画面の切替値に統一しない。

## Elevation & Depth

現行の主画面と3成果にはbox-shadowの指定がない。明るい地、淡い成果面、白い閲覧面、細い罫線、余白で領域を区分する。フォーカスのoutlineは操作位置の表示であり、影や奥行きのトークンではない。

### Named Rules

**The 平面の区分 Rule.** 領域の区別には余白、罫線、背景色を使う。影や疑似的な紙質・棚を視覚言語へ追加しない。

## Shapes

主画面は直線を基本にする。仕事の選択、成果面、工程の区切りは四角い輪郭を保つ。主操作・表示モードの外枠は `rounded.action`、入力・補助操作・表示モードの選択部は `rounded.control`。成果側も操作部は小さな角丸を使うが、状態ラベルはreconciliation（2px）、minutes（3px）、salesは角丸指定なしである。状態ラベルを丸いピルへ置き換える規則はない。

## Components

[部品のHTML/CSSと補足情報](docs/design.json)も、配布用のデザイン記録として同梱している。

sidecarは主画面から抽出した10部品の自己完結HTML/CSS見本。CSS変数は実装の名前を参照し、単独表示用に同じ実値のfallbackを持つ。元のHTML・ARIA状態を表し、業務処理や画面遷移を実行するJavaScriptは収録しない。部品の書体はホストの同梱WorkGuideを使用し、未登録の環境では指定fallbackへ下がる。

### Buttons

主操作は濃いインク色の面と白文字。frontmatterの `button-primary` に従い、hoverは（#205769）へ変化する。矢印は元実装のinline SVG。共通のfocus-visibleは輪郭（3px）、間隔（5px）で示す。

文字リンク型は下線と `button-text` の余白、hoverは赤茶。補助操作は `button-quiet` に細い枠（#8aa39e）を加え、選択時はインク色と白文字になる。無効なbuttonは既存のopacity（.48）を使う。明示的なhover／active指定がない部品へ新しい状態演出は足さない。

native成果の主要操作はsalesが赤茶、minutesとreconciliationがインク色。hover色、padding、font-weightは個別rendererの値を維持する。この差を主画面のprimaryへ混ぜない。

### Navigation

仕事の選択は補助面のボタンを隣接させ、選択中を赤茶と白文字で示す。状態は `aria-current` にも保持する。主画面にある唯一の装飾的な遷移は、この選択の背景色・文字色（.22s、cubic-bezier(.16,1,.3,1)）。`prefers-reduced-motion: no-preference` の場合だけ有効。

表示モードは淡い外枠の中に小さな選択部を置き、`aria-pressed` で状態を持つ。ヘッダー内ナビゲーションと記録タブは下線で現在位置を示す。資料のファイル選択は白い面と細い境界で現在行を示し、長い名前を折り返す。

### Inputs / Fields

ファイル検索は白地、灰緑の境界（#779796）、小さな角丸と明確なラベル。placeholderは（#5c727a）、caretは赤茶。focusは共通輪郭を使う。主画面に専用の入力エラー／無効スタイルはないため、状態を創作しない。

### Chips / Status

形式を示す小ラベルと、保留を文で説明する状態表示を分ける。sidecarには保留文の `state-note` を収録する。静的な説明でありクリック操作ではない。完了・承認を推定するバッジに変えない。

### Cards / Containers

成果のまとめは補助面に赤茶の上辺（1px）、内部は `result-panel` の余白を使う。影と角丸を付けない。資料一覧は補助面、閲覧領域は白と罫線。これらを同じ装飾カードへ均一化しない。

### Flow step

工程への入口は細い上罫線、番号、仕事の言葉、短い補足の組合せ。hoverではタイトルの下線が現れ、focusでは共通輪郭が現れる。番号は工程順であり、装飾のkickerとして転用しない。

## Do's and Don'ts

### Do:

- Do 同梱の和文書体を見出しへ適用し、長い日本語は意味の単位で折り返す。
- Do 色面と罫線で読む領域を分け、状態の文を残す。
- Do キーボードのフォーカスを輪郭で示し、狭い幅では既存の読み順で縦に並べる。
- Do 主画面の色変化は動きを減らす設定を尊重する。

### Don't:

- Don't 装飾的な紙質、棚、立体的な影を足す。
- Don't 架空例や人の検収未実施の表示を、見栄えを理由に省略する。
- Don't 主画面の寸法を成果画面へ一律に上書きしたり、未確認の字体・色差を共通トークンとして扱ったりする。
