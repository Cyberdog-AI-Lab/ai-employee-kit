# 検証範囲と配布物

現行版は、普通の仕事の言葉で行った別AIセッション間の模擬ヒアリングから社員定義を作り、3つのnative Codex会話で架空資料を処理した例です。生成・社員構造・Skillの読込み・業務実行・検算・人の検収を区別しています。人の検収は全例falseです。

[2026年11月5〜6日の生成・実行と画面確認](validation-v004.md)に、各run、原資料からの検算205項目、実ブラウザでの確認範囲と限界を記載しています。2026年11月8日の配布整理では業務を再実行せず、確認済みプレビューの入力・定義・成果を同じbytesでsampleへ移しました。

## 再現できる静的・回帰検査

Python 3.10以降と既存のPyYAML、JavaScriptの検査にはNode.jsを使います。必要なPython依存はscripts/requirements-validation.txtに記載しています。

```sh
python3 -B scripts/verify_samples.py
python3 -B scripts/test_samples.py
python3 -B scripts/test_current_trace.py
python3 -B scripts/test_trace_v003.py
python3 -B scripts/test_regeneration_v004.py
python3 -B scripts/test_employee_workspace.py
python3 -B scripts/test_prepare_sample_workspace.py
python3 -B -m unittest discover -s dashboard -p test_dashboard.py
node dashboard/test_markdown_view.cjs
node dashboard/test_source_pages.cjs
```

| 検査 | 今回の合格数 | 意味 |
| --- | --- | --- |
| verify_samples | 717 | 配布ファイル、原対話・台帳、定義、現在run、入力・成果hashの対応 |
| test_samples | 25 | 現行社員の配布構造・参照・出所の拒否動作 |
| test_current_trace | 30 | 従来の追跡契約を小さな人工fixtureで検査 |
| test_trace_v003 | 63 | 逐次ヒアリング・表示変換・子要素参照・旧形式の互換性 |
| test_regeneration_v004 | 72 | 再生成・新run・表示修正の対応、原文やhash改変の拒否 |
| test_employee_workspace | 126 | 社員構造・リンク境界の人工fixture |
| test_prepare_sample_workspace | 24 | コピー補助の人工fixture |
| dashboard HTTP | 32 | 許可されたファイルの表示と配信境界 |
| Markdown | 17 | 原文・構造の表示と安全なリンク処理 |
| 原文ページング・検索 | 11 | 分割・検索位置・Unicode・空状態 |

人工fixtureの合格を業務実行や人の承認に数えていません。旧v002配布の回帰32件と旧v003配布559項目は、配布外に保全した版でも確認しました。従来の検査分岐は残し、現行のデフォルト検査は旧プレビューを必要としません。

## 配布に含めるもの

- キットの正本、仕様、Q&A、テンプレート、interview/generate Skill。
- 3社員の現行AGENTS・Skill、架空入力、ヒアリング、最新runの実際の成果。
- 原対話・各往復の出所、回答台帳、表示変換、生成・実行・検算の小さな確認記録。
- 再生成と表示修正の前後を既存の厳密な検査で照合するための、hashで固定した非実行の原物。records/prior-definitionとrecords/prior-uiはこの検査の依存資料で、最新成果には表示しません。
- ダッシュボード、そのローカル資材・ライセンス、デザイン記録、検査スクリプト。

作業用previews、private、草稿、バックアップ、画面キャプチャ、全nativeログ、プロフィール、キャッシュ、準備・配布状態の中間manifestはGitに含めません。外部Impeccable本体はプロジェクト内に別途インストールし、Git管理外とします。

## 記録の時点と限界

source_commitは実在するキット基準46a32645334997330a395cf1ea5be827892037bfです。生成・実行記録内の「未コミット」等は、その記録を作成した時点を表します。後から架空の公開URLやcommitへ書き換えません。生成時の「業務未実行」と、後続の実行・表示修正は別記録です。

自動Skill発見の独立証明と人の検収は未実施です。売上の金額集計保留、会議の担当・期限不明、請求照合の要確認を維持しています。日本語フォントの同梱で成果HTML/CSSが約13MBとなるものがあり、初回表示の重さが残ります。

生成済み定義・原対話・成果・外部ライセンスのbytesは実行証拠と照合するため保持します。これらにはMarkdownの改行用末尾空白や末尾の空行等が含まれ、git diff --checkの診断が残る場合があります。配布整理で原物を整形し直したり、hashを更新して検査を通したりしていません。
