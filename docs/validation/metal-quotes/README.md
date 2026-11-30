# 汐路板金　K-17再見積の実演記録

[比較画面](http://127.0.0.1:8765/#compare) ／ [社長向け比較表](http://127.0.0.1:8765/preview/metal-quotes/outputs/intake/report.html) ／ [得意先への質問メール案](http://127.0.0.1:8765/source/metal-quotes/outputs/intake/question.txt) ／ [自分で社員に頼む手順](../../../sample/metal-quotes/README.md)

| 原資料で照合した条件 | 前回の製作・見積 | 今回の依頼 |
| --- | --- | --- |
| 数量 | [見積Excel](http://127.0.0.1:8765/download/metal-quotes/inputs/quotation.xlsx)「御見積書」D10の20個 | [依頼メール](http://127.0.0.1:8765/source/metal-quotes/inputs/request.txt)本文の50個。30個増 |
| 図番・版・板厚 | [製作指示控え](http://127.0.0.1:8765/preview/metal-quotes/inputs/order-traveler.pdf)の完了記入と受注 S-260721・製図 26-071 を[確定図 A版](http://127.0.0.1:8765/preview/metal-quotes/inputs/K-17-A.pdf)の表題欄・控え番号に照合。K-17、1.6 mm | [添付図 B版](http://127.0.0.1:8765/preview/metal-quotes/inputs/K-17-B.pdf)の表題欄と側面図に2.0 mm。0.4 mm増 |
| 仕上げ | 見積ExcelのC10とA版に亜鉛めっき | B版の仕上げ欄は空欄。受付が継続・別処理・処理不要のどれかを水野様に確認 |

## キットから実行まで

1. ブランチ `hayukataishi/small-business-sample-scenarios` の `548013fd52307960a25af8cb9bbc66007a5970ec` で、3案の企画、こよみ弁当10社版、比較画面、関連試験と代表画面を66ファイルのローカルコミットに収録。町工場の作成はこの区切りの後に開始。
2. キットの `ai-employee-interview` を使い、聞き手・社長・受付をCodexが演じた。[ヒアリング全文](../../../sample/metal-quotes/interview.md)から[42項目の台帳](../../../sample/metal-quotes/records/answers.json)と[生成引継ぎ](../../../sample/metal-quotes/records/handoff.json)を作成した。通常のconfirmedは0件。
3. `ai-employee-generate` に従い、K外の草稿と空の試験workspaceを分離。仕様・Q&A・テンプレートの実ファイルからAGENTS、業務Skill、CLAUDEの取り込みとCodexの相対リンクを作成した。試作1.0が新図の板厚と旧見積の納入条件まで聞き返したため、追加の架空対話で確認範囲を明確にし、別の草稿・配置先へ1.1を生成した。新旧の識別子を[生成記録](../../../sample/metal-quotes/records/generation.json)に保存した。Impeccableは未導入で、比較表の書式は生成担当が設計した。
4. 1.1版の独立した2か所で、新しいCodex会話へ同一の依頼文を渡した。本試験は原資料5点、欠落試験は前回確定図のPDFだけを取り除いた4点。どちらも開始時の成果フォルダは空で、ヒアリング・企画・比較結果を渡していない。初期コンテキストの社員AGENTSとSkill一覧、選択宣言、Skill本文・Excelの読取り、PDF画像の表示、発行の各イベントを別々に確認した。[実行記録・セッションID・入出力のSHA-256](../../../sample/metal-quotes/records/execution.json)
5. 本試験の質問メールは仕上げについての1件。欠落試験では受注控えに使用版Aとある一方、図面本体がないため板厚差を保留した。今回の2.0 mmと数量差30個は引き継ぎ、A版の探索を社内の製作担当へ、仕上げの確認だけを得意先へ分けた。[欠落試験の実出力](../../../sample/metal-quotes/records/missing-drawing.json)

## 作成時点の配布・画面の確認

以下は社員を追加した時点の記録です。[現行3社員の配布検査](../../validation.md)

| 点検 | 結果 |
| --- | --- |
| 原資料との独立照合 | 図面PDF3点を画像化して目視し、Excelを再度開いて対象セルを照合。数量・板厚・改訂・仕上げ・根拠・欠落時の保留など[12項目](../../../sample/metal-quotes/records/verification.json)が一致 |
| 配布・コピー | 5社員906項目合格。正式なコピー手順でK外へ出し、全ファイルの内容一致と配置構造を確認 |
| ブラウザ | PC幅1280px・スマホ幅390pxの両方で、町工場列の全10リンクをクリック。Excel取得のSHA-256を確認。既存4社員の主要成果と水道の企画に遷移。社員5人のカタログ表示エラー0件。[PCの比較表](report-1280.png) ／ [スマホ幅の比較表](report-390.png) |
| 既存動作 | ダッシュボードHTTP回帰35件、弁当8件、既存会議の担当切替・印刷表示のブラウザ試験が合格。稼働サーバーから弁当22ファイルと町工場8ファイルを取得し、公開した原票・成果の全バイトを照合 |

キットrootで `python3 -B scripts/verify_samples.py` により配布を検査できる。今回の原資料との検算は、pypdfとopenpyxlを利用できるPythonで `python3 -B scripts/test_metal_quotes.py` を実行する。[ブラウザの回帰試験](../../../dashboard/test_metal_quotes_browser.cjs)は、ローカルサーバーとPlaywright・Chromiumを使用する。

検証範囲はこの架空案件とデスクトップ上の2つの表示幅。実工場での検収、実機スマートフォン、紙への印刷、Claude Codeでの業務実行は未検証。
