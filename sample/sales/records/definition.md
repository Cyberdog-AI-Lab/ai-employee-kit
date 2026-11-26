# 定義記録 — 売上整理担当

## 2026年11月20日の再生成

月と店別の資料の揃いを先に見て、店舗には該当伝票と元の行をまとめて照会し、全店に共通する金額条件は経理へ聞く。 元の台帳に追加した原文 case01:answer:015 はSKL-007/008に対応する。[生成への引継ぎ](handoff-review.json)・[今回の試験記録](generation-review.json)。



生成版：impeccable-v004。生成日時：2026-11-05T06:16:09.311991+00:00。

凍結した別AIセッション間の模擬ヒアリングを再利用。通常confirmed=0、人の検収false。原対話・回答台帳・発言IDと未決事項を変更していない。

今回の利用者依頼は再生成と架空試験、HTMLデザイン刷新を許可する。通常業務の採用・人の検収・外部送信の許可ではない。

原台帳は [answers.json](answers.json)、原対話は [dialogue.json](dialogue.json)、引継ぎは [handoff.json](handoff.json)。

生成時点では新しい業務実行は未実施。実行後の状態は別のexecution/verification記録に残す。

## 生成・配置の観察

<a id="gen-001"></a>

- GEN-001: K/D/Wの実パス分離と祖先指示を点検。Dは非実行名で自動発見対象外。

<a id="gen-002"></a>

- GEN-002: 実際に適用した仕様・テンプレート・generate・Impeccableのhashを生成記録に保持。

<a id="gen-003"></a>

- GEN-003: 42IDとパラメータ子要素、出力位置、原根拠、今回の実装追加を分離して対応。

<a id="gen-004"></a>

- GEN-004: ユーザーの今回の架空試験依頼を記録。模擬回答をconfirmedへ昇格せず、人の検収false。

<a id="gen-005"></a>

- GEN-005: 構造・ローカル読み書きとネイティブ認識・業務実行を分ける。実行確認はこの生成段階では未実施。

<a id="gen-006"></a>

- GEN-006: 前回生成版と現行Wの一致を確認。前回/現行/新案の差分と旧版をキット外に保全。

<a id="gen-007"></a>

- GEN-007: AGENTS/CLAUDE/.claude正本と同じW内の相対.agentsリンクを配置候補に含める。配置時に構造検査する。

## 項目対応

| ID | 状態 | 根拠 | 出力 |

| --- | --- | --- | --- |

| EMP-001 | proposed | case01:answer:001, case01:answer:002 | AGENTS.md#emp-001 |

| EMP-002 | proposed | case01:answer:001, case01:answer:004, case01:answer:014 | AGENTS.md#emp-002 |

| EMP-003 | proposed | case01:answer:004, case01:answer:009, case01:answer:011, case01:answer:012, case01:answer:013 | AGENTS.md#emp-003 |

| EMP-004 | proposed | case01:answer:008 | AGENTS.md#emp-004 |

| EMP-005 | proposed | case01:answer:003 | AGENTS.md#emp-005 |

| EMP-006 | proposed | case01:answer:002, case01:answer:007, case01:answer:014 | AGENTS.md#emp-006 |

| EMP-007 | proposed | case01:answer:007, case01:answer:012 | AGENTS.md#emp-007 |

| EMP-008 | proposed | case01:answer:004, case01:answer:005, case01:answer:006, case01:answer:010, case01:answer:011, case01:answer:014 | AGENTS.md#emp-008 |

| EMP-009 | proposed | case01:answer:008, case01:answer:009 | AGENTS.md#emp-009 |

| EMP-010 | proposed | case01:answer:011 | AGENTS.md#emp-010 |

| EMP-011 | proposed | case01:answer:009 | AGENTS.md#emp-011 |

| EMP-012 | proposed | case01:answer:001, case01:answer:008 | AGENTS.md#emp-012 |

| EMP-013 | unanswered |  | AGENTS.md#emp-013 |

| SKL-001 | fixed-default | Q-S01, skill-001 | .claude/skills/work-001/SKILL.md:frontmatter.name |

| SKL-002 | proposed | case01:answer:001, case01:answer:002, case01:answer:004, case01:answer:011 | .claude/skills/work-001/SKILL.md:frontmatter.description |

| SKL-003 | proposed | case01:answer:001 | .claude/skills/work-001/SKILL.md#skl-003 |

| SKL-004 | proposed | case01:answer:003, case01:answer:005, case01:answer:006, case01:answer:010 | .claude/skills/work-001/SKILL.md#skl-004 |

| SKL-005 | proposed | case01:answer:006 | .claude/skills/work-001/SKILL.md#skl-005 |

| SKL-006 | proposed | case01:answer:002, case01:answer:005, case01:answer:006, case01:answer:010, case01:answer:011, case01:answer:012, case01:answer:013, case01:answer:014 | .claude/skills/work-001/SKILL.md#skl-006 |

| SKL-007 | proposed | case01:answer:002, case01:answer:007, case01:answer:008, case01:answer:014 | .claude/skills/work-001/SKILL.md#skl-007 |

| SKL-008 | proposed | case01:answer:007 | .claude/skills/work-001/SKILL.md#skl-008 |

| SKL-009 | proposed | case01:answer:004, case01:answer:009, case01:answer:011, case01:answer:012, case01:answer:013, case01:answer:002, case01:answer:007, case01:answer:008, case01:answer:014 | .claude/skills/work-001/SKILL.md#skl-009 |

| SKL-010 | proposed | case01:answer:009, case01:answer:014 | .claude/skills/work-001/SKILL.md#skl-010 |

| SKL-011 | proposed | case01:answer:003 | .claude/skills/work-001/SKILL.md#skl-011 |

| SKL-012 | unanswered |  | .claude/skills/work-001/SKILL.md#skl-012 |

| SKL-013 | proposed | case01:answer:004, case01:answer:008 | .claude/skills/work-001/SKILL.md#skl-013 |

| FIX-001 | fixed-default | /Users/mac/orca/workspaces/ai-employee-kit/beginner-interview-samples-20261102/formats/employee-format-spec.md#4 | AGENTS.md#fixed-rules |

| FIX-002 | fixed-default | /Users/mac/orca/workspaces/ai-employee-kit/beginner-interview-samples-20261102/formats/employee-format-spec.md#4 | AGENTS.md#fixed-rules |

| FIX-003 | fixed-default | /Users/mac/orca/workspaces/ai-employee-kit/beginner-interview-samples-20261102/formats/employee-format-spec.md#4 | AGENTS.md#fixed-rules |

| FIX-004 | fixed-default | /Users/mac/orca/workspaces/ai-employee-kit/beginner-interview-samples-20261102/formats/employee-format-spec.md#4 | AGENTS.md#fixed-rules |

| FIX-005 | fixed-default | /Users/mac/orca/workspaces/ai-employee-kit/beginner-interview-samples-20261102/formats/employee-format-spec.md#4 | AGENTS.md#fixed-rules |

| FIX-006 | fixed-default | /Users/mac/orca/workspaces/ai-employee-kit/beginner-interview-samples-20261102/formats/employee-format-spec.md#4 | AGENTS.md#fixed-rules |

| FIX-007 | fixed-default | /Users/mac/orca/workspaces/ai-employee-kit/beginner-interview-samples-20261102/formats/employee-format-spec.md#4 | AGENTS.md#fixed-rules |

| FIX-008 | fixed-default | /Users/mac/orca/workspaces/ai-employee-kit/beginner-interview-samples-20261102/formats/employee-format-spec.md#4 | AGENTS.md#fixed-rules |

| FIX-009 | fixed-default | /Users/mac/orca/workspaces/ai-employee-kit/beginner-interview-samples-20261102/formats/employee-format-spec.md#4 | AGENTS.md#fixed-rules |

| GEN-001 | observed |  | <record-root>/definition.md |

| GEN-002 | observed |  | <record-root>/definition.md |

| GEN-003 | observed |  | <record-root>/definition.md |

| GEN-004 | unanswered |  | <record-root>/definition.md |

| GEN-005 | not-inspected |  | <record-root>/definition.md |

| GEN-006 | not-inspected |  | <record-root>/definition.md |

| GEN-007 | not-inspected |  | <record-root>/definition.md |



## 残る未決

呼称・任意の好み等の未回答、資料由来のsource-only条件、判断を人へ返す条件は原台帳のまま保持する。技術形式・デザイン手順は今回のAI実装選択であり、模擬回答者の発言ではない。

