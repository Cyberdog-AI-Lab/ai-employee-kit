# 同梱3社員の検証範囲

比較表で開く原資料と成果は、それぞれの社員フォルダに保存した架空案件の実ファイルです。各社員の `records/generation.json` に生成時の定義、`records/execution.json` に試験実行で使った版と入出力、`records/verification.json` に照合結果があります。今回の配布検査はこれらの保存物を使います。

| 社員 | 原資料と照合した結果 | 対照試験・記録 |
| --- | --- | --- |
| こよみ弁当 | 10社のFAXで138食。電話4件の反映後は日替わり84食・幕の内56食で、厨房と積込がともに140食。B社の受渡場所を配達前に確認。 | [変更前の票・変更後の票・重複読取りの検算](validation/bento-orders/README.md) |
| 汐路板金 | K-17の数量は20個から50個、板厚は1.6 mmから2.0 mm。今回図面の仕上げ欄は空欄で、受付が得意先に確認。 | [確定図の欠落時に板厚差を保留する試験](validation/metal-quotes/README.md) |
| 東町設備 | 201号室の混合栓1台・税別18,000円を転記。止水栓2個は金額を空欄にして職長へ照会。 | [発行済み控え・入力済み下書きを個別に差し替える試験](validation/plumbing-billing/README.md) |

## 配布と回帰試験

Python 3.10以上を使用します。配布・配置検査にはPyYAML、町工場と水道設備の原票検査にはopenpyxlとpypdfが必要です。閲覧用サーバーはPython標準ライブラリで動きます。

```sh
python3 -m pip install -r scripts/requirements-validation.txt
python3 -B scripts/verify_samples.py
python3 -B scripts/test_samples.py
python3 -B scripts/test_employee_workspace.py
python3 -B scripts/test_prepare_sample_workspace.py
python3 -B scripts/test_current_trace.py
python3 -B scripts/test_trace_v003.py
python3 -B scripts/test_regeneration_v004.py
python3 -B scripts/test_bento_orders.py
python3 -B scripts/test_metal_quotes.py
python3 -B scripts/test_plumbing_billing.py
python3 -B -m unittest discover -s dashboard -p test_dashboard.py
node --test dashboard/test_markdown_view.cjs dashboard/test_source_pages.cjs
```

配布検査は3社員の構造、相対リンク、原資料・定義・実行・成果のハッシュを照合します。コピー補助は社員フォルダをキット外の新しい場所へコピーし、元とコピーの内容を比較します。各社員のREADMEに実行例があります。[社員一覧](../sample/README.md)

11月30日の配布検査は212項目、配布構造の回帰は32件、社員構造126件、コピー補助25件が合格しました。業務別の検算・回帰は弁当8件、町工場12件、水道設備16件です。ダッシュボードのHTTP試験36件には、廃止した社員名で原文・プレビュー・原本を要求したときの拒否も含みます。

ダッシュボードを起動し、PlaywrightとChromiumを用意した環境で次のコマンドを実行します。インストール済みChromeの実行ファイルは `CHROME_PATH`、別ポートを使う場合は `DASHBOARD_PORT` で指定できます。

```sh
node --test dashboard/test_bento_orders_browser.cjs dashboard/test_metal_quotes_browser.cjs dashboard/test_plumbing_billing_browser.cjs
```

比較表からヒアリング・定義・業務手順、原票、比較用の票、実際の成果を開き、画面幅1280px・390pxで照合します。原本の取得は登録済みファイルとバイト単位で比較します。[PC表示](validation/dashboard-compare/pc-1280-full.png) ／ [スマホ幅表示](validation/dashboard-compare/mobile-390-full.png)

旧形式の追跡・再生成検査は小さな人工データで再現できます。旧形式固有の変換記録を検査するときだけ、該当する版のキットを `test_trace_v003.py` または `test_regeneration_v004.py` の `--legacy-root` に指定します。

## 記録の読み方

架空の担当者役の回答は試験用の提案です。キットからの生成・配置、業務用の会話で観察したAGENTSやSkillの読込み、架空業務の実行、原票との照合を各実演記録に分けて記載しています。今回の配布整理に伴う新しい社員業務の実行、人による業務検収、実機スマートフォンとClaude Codeでの動作確認は行っていません。
