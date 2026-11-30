# こよみ弁当の受注係

11月18日の昼食を届ける架空のお弁当屋です。前日に届いた注文FAXは10社分。電話で4件の変更が入り、みなと印刷からは同じ品の数量を二度直したいと連絡が来ました。

| 11月18日の票 | 日替わり | 幕の内 | 厨房・積込 |
| --- | ---: | ---: | ---: |
| [注文FAX 10枚で作った票](outputs/fleet-change/fax-only.html) | 79食 | 59食 | 138食 |
| [電話4件を反映した票](outputs/fleet-change/report.html) | 84食 | 56食 | **140食** |

**配達担当は出発前にB社へ受渡場所を確認します。** 幕の内8食は積込予定数に含みます。厨房は品別の仕込み数、配達は各社の積込数・場所・希望時刻を見ます。店主は票の下の「店主の照合控え」を開き、みなと印刷の日替わりが18→22→20食になった順番を元FAXと2枚のメモで確かめられます。

[ダッシュボードの成果画面](http://127.0.0.1:8765/#bento-orders/outputs)から票と原票を開けます。ローカルでは社員フォルダをそのまま保存し、票のHTMLをブラウザで開いて印刷してください。原票の相対リンクは同じフォルダ構成で動きます。[10枚のFAXと4枚のメモ](inputs/) ／ [初回の読取り明細](outputs/fleet-change/fax-only.json) ／ [電話反映後の読取り明細](outputs/fleet-change/report.json)

## 自分で発行する

1. キットのルートで未使用のコピー先を指定します。表示されたコピー先を作業場所にして、画像を開けるCodexで新しい会話を始めます。

   ```sh
   python3 -B scripts/prepare_sample_workspace.py bento-orders ../koyomi-trial
   ```

2. 「2026年11月18日の昼食です。inputs/ にあるPDFの注文FAXだけを全部開いて、厨房票・会社別の積込票・店主控えを作って。実行名は trial-fax」と依頼します。
3. 「同じ納品日で、inputs/ のFAXと手書き写真を全部開き、電話を受付順に反映して。実行名は trial-change」と依頼します。
4. 「同じ原票一式をもう一度渡します。みなと印刷の注文FAXと最初の電話メモは重ねて渡した扱いで、もう一度原票から発行して。実行名は trial-repeat」と依頼し、それぞれの `outputs/<実行名>/report.html` を見比べます。

社員はPDFの全ページをPopplerの `pdftoppm`（PATH上またはCodex同梱版）で画像化し、写真と合わせて読み取ります。検算・発行にはPython 3.10以降を使います。別のOCR契約やAPIキーは不要です。

## 作成と検証

[店主・受付係との模擬ヒアリング](interview.md) → [回答台帳](records/answers.json) → [生成した社員定義](AGENTS.md)・[業務スキル](.claude/skills/work-001/SKILL.md) → [3回の業務試験](records/execution.json)・[独立検算](records/verification.json)。[定義記録](records/definition.md)に改訂経緯があります。A工場・B社のFAXとA工場の電話メモは従来の採用原票のままです。追加8社のFAXと電話写真3枚は架空の制作物で、ヒアリングはAIによる模擬回答です。

少量から試したい方は、従来の2社だけの[初回20食](outputs/nov18-change/fax-only.html)・[変更後23食](outputs/nov18-change/report.html)をご覧ください。実店舗での運用、店主による検収、Claude Codeでの実行は未検証です。
