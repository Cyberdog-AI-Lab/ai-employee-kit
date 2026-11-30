"""Publish a comparison and a mail draft transcribed from the selected source files."""
import argparse
import hashlib
from html import escape
import json
from pathlib import Path
import re
import shutil
import tempfile
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[1]
DEFINITION = ("AGENTS.md", "CLAUDE.md", ".claude/skills/work-001/SKILL.md",
              ".claude/skills/work-001/references/issue.md", "scripts/issue.py")
COLUMNS = ("条件", "前回", "今回", "差・要確認", "根拠")
STATES = {"差あり", "要確認", "一致", "未確認"}
STYLE = """
*{box-sizing:border-box}body{margin:0;color:#18323c;background:#f4f6f4;font:16px/1.65 system-ui,sans-serif}main{max-width:1120px;margin:0 auto;background:white;padding:clamp(18px,4vw,50px)}header{border-top:6px solid #205662;padding-top:18px}h1{margin:.25em 0;font-size:clamp(24px,4vw,36px);line-height:1.25}header p{margin:0;color:#365e67}.decision{margin:22px 0;padding:12px 18px;background:#fbf2df;border-left:4px solid #9b6319}table{border-collapse:collapse;width:100%;font-size:15px;line-height:1.5}th,td{text-align:left;vertical-align:top;padding:12px 9px;border-bottom:1px solid #bfcfd1}thead th{background:#234d57;color:white}tbody th{min-width:85px}td b{display:block;color:#28555e}td b.hold{color:#874a0b}td:last-child{font-size:13px}a{color:#195661;overflow-wrap:anywhere}footer{margin-top:20px;color:#51676b;font-size:14px}
@media(max-width:720px){table,tbody,tr,td,tbody th{display:block}thead{position:absolute;clip-path:inset(50%);width:1px;height:1px;overflow:hidden}tbody tr{margin-top:14px;border:1px solid #b3c9cc}tbody th{background:#e4eeed}td{display:grid;grid-template-columns:5em 1fr;gap:6px;padding:8px 10px}td:before{content:attr(data-label);color:#3a5e64;font-size:13px}td:last-child{border:0}}
@media print{main{max-width:none;padding:0}body{background:white;font-size:10pt}table{font-size:9pt}td:last-child{font-size:8pt}tr{break-inside:avoid}a{color:inherit;text-decoration:none}}
"""

def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def required(value):
    if not isinstance(value,str) or not value.strip():
        raise ValueError("空の記載があります。")
    return value.strip()

def issue(reading, run_id):
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}",run_id):
        raise ValueError("実行名には英数字・ハイフン・下線を使用してください。")
    inputs = {}
    for name in reading["sources"]:
        path = ROOT / name
        if path.resolve() != path or not path.is_relative_to(ROOT / "inputs") or not path.is_file():
            raise ValueError("指定原票は inputs 内の実ファイルに限ります。")
        inputs[name] = digest(path)
    if not inputs or not reading["rows"]:
        raise ValueError("対象原票と比較する条件が必要です。")
    rows = []
    cited = set()
    for row in reading["rows"]:
        if row["status"] not in STATES or not row["evidence"]:
            raise ValueError("各行に状態と根拠を記入してください。")
        evidence = []
        for name, location in row["evidence"]:
            if name not in inputs:
                raise ValueError("根拠が今回の原票にありません。")
            cited.add(name)
            evidence.append(f'<a href="../../{quote(name)}">{escape(required(reading["source_labels"][name]))}</a> {escape(required(location))}')
        state = row["status"]
        mark = ' class="hold"' if state in ("要確認","未確認") else ""
        cells = [escape(required(row["previous"])), escape(required(row["current"])),
                 f'<b{mark}>{state}</b>{escape(required(row["action"]))}', "<br>".join(evidence)]
        row_html = "".join(f'<td data-label="{label}"><div>{value}</div></td>' for label,value in zip(COLUMNS[1:],cells))
        rows.append(f'<tr><th scope="row">{escape(required(row["item"]))}</th>{row_html}</tr>')
    if cited != set(inputs):
        raise ValueError("選んだ原票には、それぞれ照合した欄を記入してください。")
    title = escape(required(reading["subject"]))
    decision = escape(required(reading["next_action"]))
    mail = required(reading["email"])+"\n"
    head = "".join(f'<th scope="col">{x}</th>' for x in COLUMNS)
    html = f"""<!doctype html><html lang="ja"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{title}｜見積条件比較表</title><style>{STYLE}</style>
<main><header><p>社長用　／　見積条件比較表</p><h1>{title}</h1></header><p class="decision">{decision}</p><table><thead><tr>{head}</tr></thead><tbody>{''.join(rows)}</tbody></table><footer>受付作成　／　社長の検収待ち</footer></main></html>"""
    report = dict(run_id=run_id, human_acceptance=False, parameters={"sources":list(inputs)},
                  input_sha256=inputs, definition_sha256={n:digest(ROOT/n) for n in DEFINITION}, **reading)
    base = ROOT / "outputs"
    if base.resolve() != base:
        raise ValueError("保存先を確認してください。")
    base.mkdir(exist_ok=True)
    # Reserve the final name exclusively; concurrent or repeated runs preserve prior outputs.
    dest = base / run_id
    with tempfile.TemporaryDirectory(dir=base) as temp:
        work = Path(temp)
        (work/"report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
        (work/"report.html").write_text(html,encoding="utf-8")
        (work/"question.txt").write_text(mail,encoding="utf-8")
        dest.mkdir()
        try:
            for p in work.iterdir():
                p.rename(dest/p.name)
        except OSError:
            shutil.rmtree(dest)
            raise
    return dest

if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reading",type=Path)
    parser.add_argument("run_id")
    args=parser.parse_args()
    print(issue(json.loads(args.reading.read_text(encoding="utf-8")),args.run_id))
