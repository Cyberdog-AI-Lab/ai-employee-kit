# case03 — AI同士の模擬ヒアリング

**実際の人間との会話ではありません。** 聞き手AIと別の回答者AIの実際の質問・回答を原文のまま並べています。通常のconfirmedは0、人の検収はfalseです。生成・配置・業務実行は行っていません。

聞き手 native session: `01a1a6a3-6689-7600-b4b2-ee9bfb013b27`。回答者 native session: `01a1a6a2-c072-7000-a424-582da50182b8`。

元の質問・回答の後編集はしていません。初期の曖昧な業務段取りは追加質問と追加模擬回答で補足しました。回答者の固定シナリオと補足はAI作成であり、人の業務回答ではありません。

## 現行の担当と未決

指定された架空の請求・入金資料と基準日を使い、手順書を参照して照合候補・保留・残額と根拠の確認資料を作る。銀行接続、会計消込、請求・督促は対象外。

期間・基準日等の今回の実値は取得していません。必要な値が不足する実行は停止して確認します。

- EMP-012: 実装用ツール選定と実権限は後段点検。
- EMP-013: 任意の好みは未質問・未回答。仕様の簡潔な日本語という非権限的既定を別に参照できる。
- SKL-011: 手順書適用に追加の確認が必要かは未決のまま。
- SKL-012: 追加の例・補足は任意未質問・未回答。旧例や期待値を流用しない。

## 実際の対話原文

### 往復 001 — 聞き手AI

どんなお仕事を担当していて、何を手伝ってほしいですか？

**回答者AI（架空の業務担当者）**

経理事務で、請求の表と銀行の入金の表を見比べています。合いそうなものと、調べないと分からないものを分けるのに時間がかかり、見落としも心配です。確認しやすいように整理するのを手伝ってほしいです。

出所: turn-001-question.json / turn-001-answer-original.json / answers-v001.json。

### 往復 002 — 聞き手AI

1. 整理したものは誰が何を確認するために使い、どんな形になっていると助かりますか？
2. 普段は請求の表と入金の表を、どんな順番で見比べて判断していますか？

**回答者AI（架空の業務担当者）**

1. 私が、請求と入金で合いそうなものや、調べる必要があるものを確認するために使います。それぞれが分かれている表だと見やすいです。
2. 請求の表と入金の表を見比べ、細かいところは照合の手順書を見ています。合算や手数料の扱いは覚えていません。見る順番まで正確に説明するには、手順書を確認してみないと分かりません。

出所: turn-002-question.json / turn-002-answer-original.json / answers-v002.json。

### 往復 003 — 聞き手AI

1. 請求と入金の表、照合の手順書を、今回見せてもらえますか？
2. AIに渡してよい資料の範囲と、含めてはいけない情報を教えてください。

**回答者AI（架空の業務担当者）**

1. 架空の請求一覧、入金明細、取引先一覧、照合の手順書を渡せます。
2. 今回はその架空資料を使ってください。本物の会社や個人、お客さんの情報は含めません。

出所: turn-003-question.json / turn-003-answer-original.json / answers-v003.json。

### 往復 004 — 聞き手AI

1. 照合の手順書が届きました。今回もこの手順書をよりどころに整理しますか？ 適用してよいか別の人の確認が必要なら、その役割を教えてください。
2. AIに任せたいのはどこまでで、整理した後に人が判断・対応するところはどこですか？

**回答者AI（架空の業務担当者）**

1. はい、普段も手順書を見ているので、それをもとに整理してほしいです。手順書で決まらないことは経理責任者に確認します。適用するのに別の確認が必要かまでは分かりません。
2. 合いそうなものと、調べる必要があるものを分けた確認資料を作るところまでお願いします。最終的な判断は人がします。銀行への接続、会計システムでの消込、請求や督促は任せません。

出所: turn-004-question.json / turn-004-answer-original.json / answers-v004.json。

### 往復 005 — 聞き手AI

1. ふだんの1回を思い出して、表を揃えてから確認資料を渡すまで、手順書を見ながらどんな順番で確かめ、誰に渡しているか教えてください。
2. 手順書には「いつ時点の入金までを見るか」を依頼時に指定するとあります。使う資料とその基準の日は、毎回どう伝え、書き忘れがあればどうすればよいですか？

**回答者AI（架空の業務担当者）**

1. まず使う表と、いつまでの入金を見るかを確認し、日付や金額の空欄、番号の重複を見ます。請求番号、振込名義、金額を見比べ、合算や差額があるものは手順書と取引先一覧を確認します。同じ入金を二度使っていないか、残りの金額も見ます。合いそうなものと保留を分け、保留の理由を添えて経理責任者に確認資料を渡します。
2. 頼むときに使う資料と、何月何日までの入金を見るかを伝えます。書き忘れたら、私に確認してください。

出所: turn-005-question.json / turn-005-answer-original.json / answers-v005.json。

### 往復 006 — 聞き手AI

1. 合いそうなものと保留を分けた表には、確認のために最低限どんな情報や内訳が必要ですか？
2. いつも最後に、どの数字や元の記録と照らして間違いがないか確かめていますか？ 特に見逃せない間違いも教えてください。

**回答者AI（架空の業務担当者）**

1. 請求番号、入金の明細番号、取引先と振込名義、日付、それぞれの金額と残りの金額が必要です。合いそうとした理由や、保留の理由も見たいです。入金が見つからない請求や、どの請求か分からない入金も残してください。
2. 元の請求一覧と入金明細に戻って金額を確かめます。請求の合計に対して、入金で充てた分と残りが合うか、使った入金とまだ使っていない入金の合計が元の明細と合うかを見ます。手数料は実際の入金と分けます。同じ入金を二度使うこと、違う取引先に結びつけること、差額を理由なく消すことは特に困ります。

出所: turn-006-question.json / turn-006-answer-original.json / answers-v006.json。

### 往復 007 — 聞き手AI

1. 元の請求・入金の表、出来上がり、確認のメモは、普段どう分けて管理していますか？ 名前を付けるときの決まりもあれば教えてください。
2. 確認資料は、どんな道具で開いて見られると便利ですか？ すでに対象外とした銀行や会計への接続以外にも、使わせたくない道具はありますか？

**回答者AI（架空の業務担当者）**

1. 受け取った請求と入金の表はそのまま残し、照合した結果は別に置きます。いつまでの入金を見たものかと、作った日が分かる名前にしています。確認メモもその結果と対応させて残し、前の結果は消しません。
2. 表を見られて、ブラウザでも読めると助かります。特定の道具の名前までは分かりません。今回は渡した架空資料だけで進めて、外部サービスに資料を送ったり、取引先に連絡したりしないでほしいです。

出所: turn-007-question.json / turn-007-answer-original.json / answers-v007.json。

### 往復 008 — 聞き手AI

1. 今後、照合や確認資料の作り方を変えたいときは、誰と相談して決め、決まったやり方を誰が残しますか？
2. 対象資料や基準の日が足りないとき、または途中で進めなくなったときは、何を残して知らせ、何が揃ったら再開するのがよいですか？

**回答者AI（架空の業務担当者）**

1. 経理責任者に相談して決め、決まった内容は私が記録します。照合のルールを私やAIだけで変えることはしません。
2. 使った資料、どこまで見たか、止まった理由と必要な確認を残して、私に知らせてください。元の表や途中の結果は残してください。資料と基準の日が揃い、判断が必要なことは経理責任者に確認できたら再開してほしいです。

出所: turn-008-question.json / turn-008-answer-original.json / answers-v008.json。

### 往復 009 — 聞き手AI

1. 合いそうな請求が複数ある入金や、手数料かどうか根拠がない差額は、その部分を保留にして、ほかの分かるところは整理を進めてよいですか？
2. 元の金額との合計が合わなかった場合は、出来上がった確認資料をどの状態で止め、誰に見てもらいますか？

**回答者AI（架空の業務担当者）**

1. はい、関係する請求と入金を保留にして、ほかの分かるところは進めてください。どれか一つを選んだり、差額を手数料と決めたりせず、確認が必要な理由を残してほしいです。
2. 合計が合っていない未確認の資料として止め、完成したものとしては扱わないでください。元の表と、どの合計がいくら合わないのかを残して私に知らせ、経理責任者に見てもらいます。

出所: turn-009-question.json / turn-009-answer-original.json / answers-v009.json。

### 往復 010 — 聞き手AI

ここまでをまとめます。まず任せるのは、毎回指定された架空の請求・入金資料と基準の日を使い、手順書をよりどころに確認資料を作る仕事です。請求と入金の番号、取引先と名義、日付、金額と残額、合いそうな理由や保留理由を示し、入金の見つからない請求や対応先の分からない入金も残します。
候補が複数のものや根拠のない差額は関係する請求・入金を保留にし、分かる部分は進めます。原表との合計、二重利用、取引先の取り違えを確かめ、手数料と実入金は分けます。合計が合わなければ完成扱いにせず、元表と差額を残してあなたへ知らせ、経理責任者に確認してもらいます。
原本と前の結果は保持し、銀行接続、会計消込、請求・督促、取引先連絡、外部送信はしません。方法の変更は経理責任者と相談し、あなたが記録します。今回の手順書適用に追加の確認が必要かは、まだ確認待ちとして残します。この理解で意味を取り違えたところや、抜けている大事な点はありますか？

**回答者AI（架空の業務担当者）**

話した内容と合っています。合いそうだと整理できただけで、入金の確認が全部終わったことにはしないでください。最後に人が確認するための資料が欲しいです。手順書で決まらないことは経理責任者に確認します。

出所: turn-010-question.json / turn-010-answer-original.json / answers-v010.json。

## 42ID対応と状態

| ID | 状態 | 根拠 | 出力予定位置 |
| --- | --- | --- | --- |
| EMP-001 | proposed | case03:answer:001, case03:answer:002 | AGENTS.md#emp-001 |
| EMP-002 | proposed | case03:answer:001, case03:answer:004 | AGENTS.md#emp-002 |
| EMP-003 | proposed | case03:answer:005, case03:answer:008 | AGENTS.md#emp-003 |
| EMP-004 | proposed | case03:answer:007 | AGENTS.md#emp-004 |
| EMP-005 | proposed | case03:answer:003 | AGENTS.md#emp-005 |
| EMP-006 | proposed | case03:answer:002, case03:answer:006 | AGENTS.md#emp-006 |
| EMP-007 | proposed | case03:answer:006, case03:answer:010 | AGENTS.md#emp-007 |
| EMP-008 | proposed | case03:answer:004, case03:answer:009, case03:answer:010 | AGENTS.md#emp-008 |
| EMP-009 | proposed | case03:answer:007, case03:answer:008 | AGENTS.md#emp-009 |
| EMP-010 | proposed | case03:answer:010 | AGENTS.md#emp-010 |
| EMP-011 | proposed | case03:answer:008 | AGENTS.md#emp-011 |
| EMP-012 | proposed | case03:answer:007 | AGENTS.md#emp-012 |
| EMP-013 | unanswered | 未回答/未点検 | AGENTS.md#emp-013 |
| SKL-001 | fixed-default | Q-S01, skill-001 | .claude/skills/work-001/SKILL.md:frontmatter.name |
| SKL-002 | proposed | case03:answer:001, case03:answer:002, case03:answer:004, case03:answer:010 | .claude/skills/work-001/SKILL.md:frontmatter.description |
| SKL-003 | proposed | case03:answer:001 | .claude/skills/work-001/SKILL.md#skl-003 |
| SKL-004 | proposed | case03:answer:003, case03:answer:005 | .claude/skills/work-001/SKILL.md#skl-004 |
| SKL-005 | proposed | case03:answer:005 | .claude/skills/work-001/SKILL.md#skl-005 |
| SKL-006 | proposed | case03:answer:002, case03:answer:005, case03:answer:009 | .claude/skills/work-001/SKILL.md#skl-006 |
| SKL-007 | proposed | case03:answer:002, case03:answer:006, case03:answer:007 | .claude/skills/work-001/SKILL.md#skl-007 |
| SKL-008 | proposed | case03:answer:006, case03:answer:009 | .claude/skills/work-001/SKILL.md#skl-008 |
| SKL-009 | proposed | case03:answer:009, case03:answer:010 | .claude/skills/work-001/SKILL.md#skl-009 |
| SKL-010 | proposed | case03:answer:008, case03:answer:009 | .claude/skills/work-001/SKILL.md#skl-010 |
| SKL-011 | proposed | case03:answer:002, case03:answer:003, case03:answer:004, case03:answer:010 | .claude/skills/work-001/SKILL.md#skl-011 |
| SKL-012 | unanswered | 未回答/未点検 | .claude/skills/work-001/SKILL.md#skl-012 |
| SKL-013 | proposed | case03:answer:004, case03:answer:007 | .claude/skills/work-001/SKILL.md#skl-013 |
| FIX-001 | fixed-default | /Users/mac/orca/workspaces/ai-employee-kit/beginner-interview-samples-20261102/formats/employee-format-spec.md#4 | AGENTS.md#fixed-rules |
| FIX-002 | fixed-default | /Users/mac/orca/workspaces/ai-employee-kit/beginner-interview-samples-20261102/formats/employee-format-spec.md#4 | AGENTS.md#fixed-rules |
| FIX-003 | fixed-default | /Users/mac/orca/workspaces/ai-employee-kit/beginner-interview-samples-20261102/formats/employee-format-spec.md#4 | AGENTS.md#fixed-rules |
| FIX-004 | fixed-default | /Users/mac/orca/workspaces/ai-employee-kit/beginner-interview-samples-20261102/formats/employee-format-spec.md#4 | AGENTS.md#fixed-rules |
| FIX-005 | fixed-default | /Users/mac/orca/workspaces/ai-employee-kit/beginner-interview-samples-20261102/formats/employee-format-spec.md#4 | AGENTS.md#fixed-rules |
| FIX-006 | fixed-default | /Users/mac/orca/workspaces/ai-employee-kit/beginner-interview-samples-20261102/formats/employee-format-spec.md#4 | AGENTS.md#fixed-rules |
| FIX-007 | fixed-default | /Users/mac/orca/workspaces/ai-employee-kit/beginner-interview-samples-20261102/formats/employee-format-spec.md#4 | AGENTS.md#fixed-rules |
| FIX-008 | fixed-default | /Users/mac/orca/workspaces/ai-employee-kit/beginner-interview-samples-20261102/formats/employee-format-spec.md#4 | AGENTS.md#fixed-rules |
| FIX-009 | fixed-default | /Users/mac/orca/workspaces/ai-employee-kit/beginner-interview-samples-20261102/formats/employee-format-spec.md#4 | AGENTS.md#fixed-rules |
| GEN-001 | observed | 未回答/未点検 | <record-root>/definition.md |
| GEN-002 | observed | 未回答/未点検 | <record-root>/definition.md |
| GEN-003 | observed | 未回答/未点検 | <record-root>/definition.md |
| GEN-004 | unanswered | 未回答/未点検 | <record-root>/definition.md |
| GEN-005 | not-inspected | 未回答/未点検 | <record-root>/definition.md |
| GEN-006 | not-inspected | 未回答/未点検 | <record-root>/definition.md |
| GEN-007 | not-inspected | 未回答/未点検 | <record-root>/definition.md |

FIXは仕様0.1.6-draftの固定規則です。GENの観察と試験許可は業務回答から分離し、Wは未定、通常の配置承認と人の検収はありません。

## 開示後に読んだ資料

資料はsource-onlyです。資料の記述を本人の回答に変換していません。読取り時刻・範囲・ハッシュ・開示元はanswers.jsonに記録しています。

- /Users/mac/orca/workspaces/ai-employee-kit/beginner-interview-samples-20261102/sample/reconciliation/inputs/README.md — full text — 00f813cc92ac2a5c92cc1f31d4363e24db9fd7fdf23ebd81b9ea9e43c3b94a78
- /Users/mac/orca/workspaces/ai-employee-kit/beginner-interview-samples-20261102/sample/reconciliation/inputs/bank-credits.csv — first 5 lines; full file content hash only — 8ab3e44f92e4f3b3449aa5013e6c0ecd58736b59b40ae908d7d5b5e960bb6004
- /Users/mac/orca/workspaces/ai-employee-kit/beginner-interview-samples-20261102/sample/reconciliation/inputs/customers.csv — first 5 lines; full file content hash only — a6fe4916259bfc81947fd8060dd07de1c37482cc84405aa531902aec94e2fef6
- /Users/mac/orca/workspaces/ai-employee-kit/beginner-interview-samples-20261102/sample/reconciliation/inputs/invoices.csv — first 5 lines; full file content hash only — 63dca5233515d2132f482188799ee5d7a713b6e1e020e96eca477cbd8ca707af
- /Users/mac/orca/workspaces/ai-employee-kit/beginner-interview-samples-20261102/sample/reconciliation/inputs/manifest.json — manifest initial metadata only; full file hash — 11d2cebcc03c73b2d4f9401a6656c6dfc5b999003d96bf9026c5a17102624106
- /Users/mac/orca/workspaces/ai-employee-kit/beginner-interview-samples-20261102/sample/reconciliation/inputs/matching-rules.md — full text — 105ef9b70a54a3fed5d490d8ebfba62ff6d7e7f234366c5bbdfc57779a400987

## 引継ぎ

現行台帳はanswers.json、担当境界と未決の引継ぎはhandoff.json、実際の時系列はdialogue.jsonです。過去台帳は保持しています。source-onlyの内容、模擬回答proposed、形式的導出、業務上の未決を混ぜずに利用してください。
