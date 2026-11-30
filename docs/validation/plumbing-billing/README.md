# 東町設備　桜館の11月請求準備

事務員が今月の請求Excelへ転記できるのは、201号室の混合栓交換1台・税別18,000円です。職長への照会は同室の止水栓交換2個の1件です。[比較表](http://127.0.0.1:8765/#compare) ／ [転記用Excelを読む・取得する](http://127.0.0.1:8765/preview/plumbing-billing/outputs/month-end/transfer.xlsx) ／ [職長への確認メモを読む・取得する](http://127.0.0.1:8765/preview/plumbing-billing/outputs/month-end/foreman.txt)

## 原票から請求下書きまで

| 照合した原票 | 現物の記載 | 月末の扱い |
| --- | --- | --- |
| [11/24 作業日報の写真](http://127.0.0.1:8765/preview/plumbing-billing/inputs/daily.png) | 2行目に201号室の混合栓1台、3行目に同室の止水栓2個。両方とも完了。前後の行は101・203号室。 | 現場で終わった作業を部屋ごとに区別。 |
| [追加注文書2号の写し](http://127.0.0.1:8765/preview/plumbing-billing/inputs/order-02.pdf) | 桜館管理事務所の注文 SK-02。1行目は201号室の混合栓1台×18,000円、2行目は202号室、3行目は203号室。各行とも別途・税別。 | 201号室の混合栓に合意額あり。止水栓を別途請求できる記載が見当たらず、工事に含むか職長に照会。別途の場合は発注者の合意記録を求める。 |
| [当初見積](http://127.0.0.1:8765/preview/plumbing-billing/inputs/estimate.pdf) | M-1103 は101号室の台所のみ。 | 101号室を当初工事内として追加候補から除外。 |
| [発行済み請求控え](http://127.0.0.1:8765/preview/plumbing-billing/inputs/issued.pdf) | H-1126 の対象は202号室の混合栓1台18,000円。11月の既発行控えは1通。 | 202号室を発行済みに分類。201号室とは別の工事。 |
| [入力途中の請求Excel](http://127.0.0.1:8765/preview/plumbing-billing/inputs/draft.xlsx) | 「11月請求」8行目は203号室の排水トラップ1組6,800円。9～14行の明細は未入力。 | 203号室を入力済みに分類。201号室の混合栓がこの下書きにもないことを確認。 |

追加注文の小計42,800円は、今回の候補18,000円、既発行18,000円、下書き入力済み6,800円に分かれます。転記用Excelは下書きと同じ8列。「照合控え」シートに5項目の判定と原票位置があります。止水栓の単価と金額は空欄です。

## キットで仕立てた社員と実行した社員

1. キットの `ai-employee-interview` を使い、Codexが聞き手・事務員・職長を務めた10往復を記録。業務回答の状態は proposed、通常の confirmed は0件。オーナーの架空試験依頼と担当者役の発言を別に残しました。[対話全文](../../../sample/plumbing-billing/interview.md) ／ [42項目の回答台帳](../../../sample/plumbing-billing/records/answers.json) ／ [生成引継ぎ](../../../sample/plumbing-billing/records/handoff.json)
2. `ai-employee-generate` で回答台帳の版と参照を照合し、キット外のDに非実行草稿を作成。テンプレートから生成したAGENTSと業務Skill、参照手順・照合スクリプトを別の空Wに試験配置しました。生成記録にはキット正本7点と配置版のSHA-256があります。[生成記録](../../../sample/plumbing-billing/records/generation.json) ／ [社員定義](../../../sample/plumbing-billing/AGENTS.md) ／ [請求準備の手順](../../../sample/plumbing-billing/.claude/skills/work-001/SKILL.md)
3. 通常と対照2回を、キット外の3つの社員フォルダからそれぞれ新規の `codex exec` 会話で実行。どのフォルダも開始時には社員定義・手順と今回の原票だけがあり、正解・企画・ヒアリング・以前の成果は渡していません。初期コンテキストのAGENTS、Skill一覧での発見、選択発言、実際の原票表示・Excel読取り・成果作成を別に記録しました。[実行ID・使用版・入出力ハッシュ](../../../sample/plumbing-billing/records/execution.json)
4. 日報写真はImageGenで作った架空の手書き原票です。文字と部屋・数量を目視し、紙の3帳票はPDFに描画して確認しました。請求Excelは実ブックの式と計算済み値を読み、転記ブックの両シートも描画して確認しました。社員に渡した業務入力は5原票で、事前転記CSVはありません。[原票別の検算16件](../../../sample/plumbing-billing/records/verification.json)

## 二重請求の対照試験

| 業務会話 | 変えた原票 | 201号室の混合栓／今回小計 |
| --- | --- | --- |
| 通常 `01a22aba-776b-7271-9ea0-7bb51e97e526` | 通常の5原票 | 転記候補1行／18,000円 |
| 発行済み `01a22aba-b02c-7400-9220-c2339a0d38eb` | [H-1126の対照用控え](controls/issued.pdf)に2行目を追加。他4点は同一 | 発行済み・候補0行／0円。[実行結果](../../../sample/plumbing-billing/records/control-issued.json) |
| 下書き入力済み `01a22aba-d59e-7620-a02a-92f66d668dd7` | [対照用Excel](controls/draft.xlsx)の9行目に追加。他4点は同一 | 下書き入力済み・候補0行／0円。[実行結果](../../../sample/plumbing-billing/records/control-draft.json) |

各試行で原票を保持し、止水栓は数量2個・金額保留のままメモに残りました。別途、通常版の読取りで日報4行を二度渡して発行器を実行し、同じ原票行は1件にまとまり、候補は1行18,000円でした。同じ保存名での再試行は既存成果を保持しました。[発行器の再読試験](../../../sample/plumbing-billing/records/reread.json)

再現する場合は[社員のコピーと依頼手順](../../../sample/plumbing-billing/README.md)に従います。対照試験ごとにキット外へ新しくコピーし、コピー内の `inputs/issued.pdf` または `inputs/draft.xlsx` の一方を上表の同名試験原票に差し替えます。新規の保存名で同じ依頼を出し、転記明細と小計を開いて確認できます。

## 作成時点の配布・表示の検証

以下は社員を追加した時点の記録です。[現行3社員の配布検査](../../validation.md)

- 配布6社員・979項目、K外への正式コピー、配布検査の回帰29件が合格しました。ダッシュボードのHTTP回帰36件、弁当8件、町工場の原票照合12件、既存会議の担当切替・印刷表示も合格しました。
- 配信中の8765番で、Chromeの1280px・390pxの両方から水道設備列の全10リンクをクリック。5原票・2成果の取得内容を登録済みSHA-256と照合し、Excelの両シート、メモ、ダウンロードボタンから取得する原本を確認しました。Orca内蔵ブラウザでも比較表から実際の転記明細を開きました。[PC表示](transfer-1280.png) ／ [スマホ幅表示](transfer-390.png)
- 検算は `python3 -B scripts/test_plumbing_billing.py`（pypdf・openpyxl）、配布検査は `python3 -B scripts/verify_samples.py`（PyYAML）、ブラウザ検証はローカルサーバー起動中に `node --test dashboard/test_plumbing_billing_browser.cjs`（Playwright・Chromium）で実行できます。

検証範囲はこの架空案件と対照原票です。実業務での人の検収、職長の実回答、実機スマートフォン・Microsoft Excelアプリ・Claude Codeでの動作、社外発行は未検証です。
