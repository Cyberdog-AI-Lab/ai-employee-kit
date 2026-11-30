# こよみ弁当　11月18日・10社の受注試験

[比較トップ](http://127.0.0.1:8765/#compare) ／ [原票一覧](http://127.0.0.1:8765/#bento-orders/inputs) ／ [帳票の閲覧・保存](http://127.0.0.1:8765/#bento-orders/outputs) ／ [変更後の票を直接開く](http://127.0.0.1:8765/preview/bento-orders/outputs/fleet-change/report.html)

| 実原票から発行した段階 | 日替わり | 幕の内 | 厨房 | 積込 |
| --- | ---: | ---: | ---: | ---: |
| [10社のFAX](../../../sample/bento-orders/outputs/fleet-change/fax-only.html) | 79 | 59 | 138 | 138 |
| [電話メモ4枚を追加](../../../sample/bento-orders/outputs/fleet-change/report.html) | 84 | 56 | 140 | 140 |
| 同じ原票からもう一度発行 | 84 | 56 | 140 | 140 |

| 11/17の受付 | 対象 | 変更 | 原票 |
| --- | --- | ---: | --- |
| 09:55 | みなと印刷・日替わり | 18→22（+4） | [元FAX](../../../sample/bento-orders/inputs/04-minato.pdf)・[電話](../../../sample/bento-orders/inputs/12-print-call.jpg) |
| 10:40 | A工場・日替わり | 12→15（+3） | [元FAX](../../../sample/bento-orders/inputs/01-a-factory-order.pdf)・[電話](../../../sample/bento-orders/inputs/03-phone-memo.png) |
| 11:00 | 原野設計・幕の内 | 11→8（−3） | [元FAX](../../../sample/bento-orders/inputs/05-harano.pdf)・[電話](../../../sample/bento-orders/inputs/13-design-call.jpg) |
| 11:15 | みなと印刷・日替わり | 22→20（−2） | [直前の電話](../../../sample/bento-orders/inputs/12-print-call.jpg)・[再電話](../../../sample/bento-orders/inputs/14-print-recall.jpg) |

**出発前に配達担当がB社へ受渡場所を聞く。** 数量の保留は0件。A工場・B社のFAXには希望時刻の記載がなく、票では「—」のままです。

## 原票と照合

旧2社の採用原票3点をSHA-256で照合しました。作成担当のCodexが架空の8社の注文内容と電話3件を[原票の制作内訳](fixture-design.json)に先に決め、注文用紙を画像PDFにし、3枚の電話メモを画像生成で制作しました。紙面の文字と手書きの内容を目視しました。内訳は試験用社員フォルダの外で保管しました。

店主と受付係の[模擬ヒアリング](../../../sample/bento-orders/interview.md)に多品目の扱いと再変更の聞き取りを2往復追加し、キットの正規手順で[社員定義](../../../sample/bento-orders/AGENTS.md)・[業務スキル](../../../sample/bento-orders/.claude/skills/work-001/SKILL.md)を再生成しました。独立したCodex会話をK外の社員フォルダで起動し、FAXを全ページ画像化、写真を直接読取り、配布版の発行コマンドで各票を作成しました。最初の電話反映試行では社員が独自の書式を加えたので、同じ生成版を新しい場所に配置して原票からやり直し、標準コマンドで発行した成果を掲載しました。[試験記録と各回のSHA-256](../../../sample/bento-orders/records/execution.json)

初回と変更後の10社・15品目行を、会社・品・数量・原FAX・受渡場所・希望時刻ごとに制作内訳と照合しました。電話4件は変更前後・受付順・差分・根拠の紙まで一致。再発行は14原票にみなと印刷のFAXと最初のメモを重ねて16点を渡し、ユニーク14枚を読みました。変更後と再発行の全社明細・4変更・HTML全バイトが一致しました。[読取り・注文別明細](../../../sample/bento-orders/outputs/fleet-change/report.json) ／ [検算と画面確認](../../../sample/bento-orders/records/verification.json)

## 作成時点の表示と回帰

以下は社員を追加した時点の記録です。[現行3社員の配布検査](../../validation.md)

[PC 1280px](nov18-fleet.png) ／ [スマホ幅390px](nov18-fleet-mobile.png)。厨房の品別・積込の10社・B社の確認先を表示し、店主の照合控えには必要な時に開く原票リンクを置きました。変更後HTMLは11,266バイトです。初期表示時の原票リクエストは0件。登録された全14リンクのMIMEと配布ファイルの内容を照合し、直前の電話メモを実クリックして写真が別タブに開くこと、注文FAXをPDFビューアで読めることを確認しました。

比較表は3業務×4項目を維持し、町工場・水道のセルと説明、4社員の選択、各社員の主要成果、従来の弁当2社版へのリンクを確認しました。試験を再現するには[社員README](../../../sample/bento-orders/README.md)を参照してください。キット側から `python3 -B scripts/test_bento_orders.py` で制作内訳と同梱成果を再照合できます。

全4社員の配布検査837項目、弁当の回帰8試験、ダッシュボードのHTTP回帰33試験が通り、K外への正規コピーも確認しました。既存社員の履歴・生成・配置の回帰、ダッシュボードの原文ページ分割・Markdown表示の既存試験も通りました。

実店舗・人の検収、実機スマートフォン、紙への印刷、Claude Codeでの社員実行、今回以外の手書きやFAX画質の読取精度は未検証です。
