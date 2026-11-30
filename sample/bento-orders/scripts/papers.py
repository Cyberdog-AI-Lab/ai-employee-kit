"""Prepare page images for the employee's visual reading. No order data is inferred here."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tempfile


ROOT = Path(__file__).resolve().parents[1]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def inside(folder, path):
    base = (ROOT / folder).resolve()
    target = Path(path).resolve()
    if not base.is_relative_to(ROOT) or target == base or not target.is_relative_to(base):
        raise ValueError(f"{folder} の内側のファイルを指定してください: {path}")
    return target


def pdf_pages(source, prefix):
    tool = shutil.which("pdftoppm")
    if not tool:
        bundled = Path.home() / ".cache/codex-runtimes/codex-primary-runtime/dependencies/bin/override/pdftoppm"
        if bundled.is_file():
            tool = str(bundled)
    if not tool:
        raise ValueError("PDFの画像化にはPopplerのpdftoppm（またはCodex同梱版）が必要です。")
    subprocess.run([tool, "-scale-to", "1800", "-jpeg", "-jpegopt", "quality=85",
                    str(source), str(prefix)], check=True)
    return sorted(prefix.parent.glob(prefix.name + "-*.jpg"),
                  key=lambda p: int(p.stem.rsplit("-", 1)[1]))


def prepare(names):
    work = inside("records", ROOT / "records" / "work")
    work.mkdir(parents=True, exist_ok=True)
    run = Path(tempfile.mkdtemp(prefix="reading-", dir=work))
    pages, hashes, seen = [], {}, set()
    for i, name in enumerate(names, 1):
        source = inside("inputs", name)
        relative = str(source.relative_to(ROOT))
        digest = sha(source)
        hashes[relative] = digest
        if digest in seen:
            continue
        seen.add(digest)
        if source.suffix.lower() == ".pdf":
            images = pdf_pages(source, run / f"paper-{i}")
        elif source.suffix.lower() in {".png", ".jpg", ".jpeg"}:
            images = [source]
        else:
            raise ValueError(f"対応していない原票形式: {relative}")
        if not images:
            raise ValueError(f"画像化できない原票: {relative}")
        for number, image in enumerate(images, 1):
            pages.append({"source": relative, "page": number, "image": str(image.relative_to(ROOT)),
                          "sha256": sha(image)})
    target = run / "papers.json"
    target.write_text(json.dumps({"input_sha256": hashes, "pages": pages}, ensure_ascii=False, indent=2))
    print(str(target.relative_to(ROOT)))
    for p in pages:
        print(f"{p['source']} p.{p['page']} → {p['image']}")


def load_papers(name):
    manifest = json.loads(inside("records", name).read_text())
    for source, digest in manifest["input_sha256"].items():
        if sha(inside("inputs", source)) != digest:
            raise ValueError("準備後に原票が変わりました。紙面を再度開いてください。")
    for page in manifest["pages"]:
        image = inside("inputs" if page["image"] == page["source"] else "records", page["image"])
        if sha(image) != page["sha256"]:
            raise ValueError("表示用の紙面が変わりました。画像化からやり直してください。")
    return manifest
