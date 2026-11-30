# 汐路板金の見積受付係

「前と同じK-17を、今度は50個で」。新しい図面を添えた得意先からの依頼を受け、前回の製作条件を調べる社員です。社長が値決めをする前に、数量と板厚の変更、得意先に確認する仕上げの指定を渡します。

[社長向けの見積条件比較表](outputs/intake/report.html) ／ [得意先への質問メール案](outputs/intake/question.txt) ／ [原票ごとの照合控え](outputs/intake/report.json)

## 手元で資料と答えを照合する

| 見る資料 | 紙面やセルのどこを見るか |
| --- | --- |
| [今回の依頼メール](inputs/request.txt)・[添付図面 B版](inputs/K-17-B.pdf) | メールに50個。図面1ページの表題欄に板厚2.0 mm、仕上げ欄は空欄。 |
| [前回の製作指示控え](inputs/order-traveler.pdf)・[製作確定図 A版](inputs/K-17-A.pdf) | 受注 S-260721 の完了記入と、製図 26-071 の控え番号で前回使った図面を特定。表題欄の板厚は1.6 mm。 |
| [前回見積 Excel](inputs/quotation.xlsx) | 「御見積書」のK-17行。D10は20個、C10は亜鉛めっき。今回の仕上げは受付が取引先に聞く。 |

## 自分で社員に頼む

1. キットのフォルダで次を実行します。コピー先にはキット外の新しいフォルダを指定してください。Python 3.10以降とPyYAMLを使います。

   ```sh
   python3 -B scripts/prepare_sample_workspace.py metal-quotes ../shioji-trial
   ```

2. コピー先の `shioji-trial` を作業フォルダとして、新しいCodex会話を開きます。PDFのページを画像で表示でき、Excelのセルを読める環境を使用します。発行スクリプトの実行にはPython標準ライブラリを使います。

3. 「`inputs/` の一件を原資料から照合し、社長への見積条件比較表と得意先への質問メール案を作ってください。実行名は `my-first-quote`。外部送信はしません」と頼みます。新規の `outputs/my-first-quote/` に `report.html` と `question.txt`、根拠付きの `report.json` ができます。

4. 欠落時も試すには、別の新規フォルダへもう一度コピーし、新しい会話で「今回は `inputs/K-17-A.pdf` を対象外として、それ以外の原資料で同じ仕事をしてください。実行名は `my-missing-drawing`」と頼みます。同梱の[欠落試験の照合控え](records/missing-drawing.json)は、A版PDFの実ファイルを最初から置かなかった別の実行場所で得た結果です。

## どのように作ったか

社長役・受付役との[架空ヒアリング10往復](interview.md)を、キットのヒアリングSkillで[42項目の台帳](records/answers.json)に整理しました。[引継ぎ](records/handoff.json)から生成Skillで[社員定義](AGENTS.md)と[見積受付の手順](.claude/skills/work-001/SKILL.md)を作成。試作で余分な確認が出たため、最後の1往復で先方に聞く条件を絞りました。

[定義記録](records/definition.md) ／ [生成元と改訂内容](records/generation.json) ／ [新規会話での本試験・欠落試験](records/execution.json) ／ [原資料との検算](records/verification.json) ／ [配布ファイルとSHA-256](sample.json)

企業・宛先・原資料と対話は架空です。実案件での人の検収・紙への印刷・Claude Codeでの業務実行は未検証です。
