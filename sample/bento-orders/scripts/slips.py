"""Build a fresh kitchen/loading slip from the pages the employee actually read."""
import argparse
from collections import Counter, defaultdict
from datetime import date, datetime
import json
import os
from pathlib import Path
import re
import sys
import tempfile

from papers import ROOT, inside, load_papers, prepare, sha
from slips_view import render


def integer(value):
    return type(value) is int and value >= 0


def moment(value):
    try:
        return datetime.strptime(value, "%Y-%m-%d %H:%M")
    except (ValueError, TypeError):
        return None


def item_key(name):
    return name.strip().removesuffix("弁当").strip() if isinstance(name, str) else ""


def summarize(day, papers, readings):
    pages = {(p["source"], p["page"]): p for p in papers["pages"]}
    keys = [(r["source"], r["page"]) for r in readings]
    if len(keys) != len(set(keys)) or set(keys) != pages.keys():
        raise ValueError("読取りが足りない、または重複しています。指定した各紙面を一度ずつ確認してください。")
    orders, changes, excluded, holds, memos = [], [], [], [], []
    for row in sorted(readings, key=lambda r: (r["source"], r["page"])):
        ref = {"source": row["source"], "page": row["page"]}
        customer = row.get("customer")
        if row.get("kind") == "unreadable" or not row.get("delivery"):
            holds.append(dict(ref, reason=row.get("reason") or "納品日・原票の内容を判読できません。"))
            continue
        date.fromisoformat(row["delivery"])
        if row["delivery"] != day:
            excluded.append(dict(ref, reason="対象のお届け日と異なります。"))
            continue
        if not isinstance(customer, str) or not customer.strip():
            holds.append(dict(ref, reason="注文元を特定できません。"))
            continue
        if row["kind"] == "change":
            memos.append(row)
            continue
        if row["kind"] != "fax":
            raise ValueError("原票の種類を確認してください。")
        lines = row.get("lines") or []
        if not lines or any(not item_key(line.get("item")) or not integer(line.get("qty")) for line in lines):
            holds.append(dict(ref, reason=f"{customer}の品名・個数に判読待ちがあります。"))
            continue
        if row.get("written_total") is not None and (not integer(row["written_total"])
                or row["written_total"] != sum(line["qty"] for line in lines)):
            holds.append(dict(ref, reason=f"{customer}のFAX合計と明細が合いません。"))
            continue
        for line in lines:
            orders.append(dict(ref, customer=customer, item=line["item"], qty=line["qty"],
                               original=line["qty"], place=row.get("place") or None,
                               received=row.get("received"), delivery_time=row.get("delivery_time") or None))
    def key(row):
        return row.get("customer"), item_key(row.get("item"))
    candidates = defaultdict(list)
    for order in orders:
        candidates[key(order)].append(order)
    times = Counter((key(r), r.get("received")) for r in memos)
    blocked = set()
    previous_change = {}
    for memo in sorted(memos, key=lambda m: m.get("received") or ""):
        target = key(memo)
        rows = candidates[target]
        when = moment(memo.get("received"))
        if (target in blocked or len(rows) != 1 or not when or not moment(rows[0]["received"])
                or when <= moment(rows[0]["received"]) or times[(target, memo.get("received"))] != 1
                or not integer(memo.get("before")) or not integer(memo.get("after"))
                or memo["before"] != rows[0]["qty"]):
            holds.append({"source": memo["source"], "page": memo["page"],
                          "reason": f"{memo['customer']}の変更対象・時刻・変更前後の数を受付係に確認。"})
            blocked.add(target)
            continue
        order = rows[0]
        changes.append({"customer": order["customer"], "item": order["item"], "fax": order["source"],
                        "fax_page": order["page"], "memo": memo["source"], "page": memo["page"],
                        "received": memo["received"], "before": order["qty"], "after": memo["after"],
                        "delta": memo["after"] - order["qty"], "previous_memo": previous_change.get(target)})
        previous_change[target] = memo["source"]
        order["qty"] = memo["after"]
    kitchen = Counter()
    for order in orders:
        kitchen[order["item"]] += order["qty"]
    return {"orders": orders, "kitchen": dict(kitchen), "kitchen_total": sum(kitchen.values()),
            "load_total": sum(r["qty"] for r in orders), "changes": changes, "holds": holds,
            "excluded": excluded, "readings": readings}


def issue(args):
    day = date.fromisoformat(args.date).isoformat()
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]*", args.run):
        raise ValueError("新しい実行名には英数字・ハイフン・下線を使用します。")
    dest = inside("outputs", ROOT / "outputs" / args.run)
    if dest.exists():
        raise ValueError("同名の票があります。新しい実行名を指定してください。")
    papers = load_papers(args.papers)
    readings = json.load(sys.stdin)
    result = summarize(day, papers, readings)
    config = ["AGENTS.md", "CLAUDE.md", ".claude/skills/work-001/SKILL.md",
              ".claude/skills/work-001/references/reading.md", "scripts/papers.py",
              "scripts/slips.py", "scripts/slips_view.py"]
    result.update(run_id=args.run, parameters={"delivery_date": day, "sources": list(papers["input_sha256"])},
                  definition_sha256={name: sha(ROOT / name) for name in config},
                  input_sha256=papers["input_sha256"], human_acceptance=False)
    html = render(result, papers["pages"])
    dest.parent.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as temp:
        staging = Path(temp) / "result"
        staging.mkdir()
        (staging / "report.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        (staging / "report.html").write_text(html, encoding="utf-8")
        os.rename(staging, dest)
    print(f"{dest.relative_to(ROOT)}/report.html  厨房 {result['kitchen_total']}個 / 積込 {result['load_total']}個")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    pages = commands.add_parser("pages", help="指定された原票の全ページを画像で開く準備")
    pages.add_argument("sources", nargs="+")
    slip = commands.add_parser("issue", help="今回の紙面読取りJSON配列を標準入力から受けて発行")
    for option in ("date", "papers", "run"):
        slip.add_argument("--" + option, required=True)
    args = parser.parse_args()
    if args.command == "pages":
        prepare(args.sources)
    else:
        issue(args)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, KeyError, TypeError) as error:
        sys.exit(str(error))
