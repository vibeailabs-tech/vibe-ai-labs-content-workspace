#!/usr/bin/env python3
"""Dựng một bộ poster tin từ file kê JSON rồi gom PNG vào một thư mục, đánh số theo thứ tự.

Mỗi mục trong file kê gồm một tiêu đề và một ảnh. Script chuẩn bị ảnh (đệm, phóng to khi cần),
gọi render.py của skill tin-frame cho từng mục và xếp kết quả:

    outputs/<ngày>-<tên-bộ>/
        01-<tên>.png
        02-<tên>.png
        source/posters.json            file kê đã dùng, để dựng lại
        source/01-<tên>/poster.html    kèm anh.<đuôi>

Cách dùng:
    python3 make_set.py <file-kê.json> [--only 2,3] [--date YYYY-MM-DD]

File kê tối thiểu:
    {"set": "ban-tin-ai", "posters": [{"title": "Dòng một|Dòng hai", "image": "/đường/dẫn/ảnh.jpg"}]}

Các trường khác (slug, source, crop, pad, pad_mode, pad_band, upscale, hl, nhan, so) xem SKILL.md.
Cần Google Chrome (như render.py). Đệm và phóng ảnh cần Pillow.
"""

from __future__ import annotations

import argparse
import datetime
import html
import importlib.util
import json
import re
import shutil
import subprocess
import sys
import unicodedata
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
PAD_KEYS = ("pad", "pad_mode", "pad_band")
TRAILING = ",;:–—-"
MEASURE = """<script>
document.fonts.ready.then(() => {
  const walker = document.createTreeWalker(document.querySelector("h1"), NodeFilter.SHOW_TEXT);
  const range = new Range();
  const lines = [];
  let lastTop = null;
  while (walker.nextNode()) {
    const node = walker.currentNode;
    for (const match of node.data.matchAll(/\\S+/g)) {
      range.setStart(node, match.index);
      range.setEnd(node, match.index + match[0].length);
      const top = range.getBoundingClientRect().top;
      if (lastTop === null || Math.abs(top - lastTop) > 8) {
        lines.push([]);
        lastTop = top;
      }
      lines[lines.length - 1].push(match[0]);
    }
  }
  document.body.dataset.lines = JSON.stringify(lines.map((words) => words.join(" ")));
});
</script>"""


def find_render() -> Path:
    candidates = [REPO / ".cursor" / "skills" / "tin-frame" / "scripts" / "render.py"]
    candidates += sorted(REPO.glob("*/scripts/render.py"))
    for path in candidates:
        if path.is_file() and (path.parent.parent / "tin.html").is_file():
            return path.resolve()
    raise SystemExit("Không thấy scripts/render.py của skill tin-frame trong workspace.")


def find_chrome(render_py: Path) -> Path | None:
    """Dùng đúng Chrome mà render.py dùng, để đo dòng chữ trên cùng một trình duyệt."""
    try:
        spec = importlib.util.spec_from_file_location("tin_frame_render", render_py)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module.find_chrome()
    except (Exception, SystemExit):
        return None


def photo_window(frame_dir: Path) -> tuple[int, int]:
    """Kích thước ô ảnh trong khung 1080 × 1080, đọc từ frame.css."""
    try:
        css = (frame_dir / "frame.css").read_text(encoding="utf-8")
        photo = int(re.search(r"--photo:\s*(\d+)px", css).group(1))
        inset = int(re.search(r"\.card\s*\{[^}]*?inset:\s*(\d+)px", css, re.S).group(1))
        return 1080 - 2 * inset, photo
    except (OSError, AttributeError):
        return 1036, 628


def slugify(text: str, words: int = 5) -> str:
    text = unicodedata.normalize("NFD", text.replace("đ", "d").replace("Đ", "D"))
    text = "".join(ch for ch in text if unicodedata.category(ch) != "Mn").lower()
    return "-".join(re.findall(r"[a-z0-9]+", text)[:words]) or "poster"


def title_lines(raw: str) -> list[str]:
    return [" ".join(part.split()) for part in raw.replace("|", "\n").splitlines() if part.strip()]


def parse_only(value: str | None, count: int) -> set[int]:
    if not value:
        return set(range(1, count + 1))
    try:
        chosen = {int(part) for part in value.split(",") if part.strip()}
    except ValueError:
        raise SystemExit("--only nhận số thứ tự, ví dụ 2 hoặc 2,3.")
    if not chosen or min(chosen) < 1 or max(chosen) > count:
        raise SystemExit(f"--only phải nằm trong 1–{count}.")
    return chosen


def strip_band(image, size: int, side: str, mode: str, band: int):
    """Dải ảnh cao `size` px để nối vào mép trên hoặc mép dưới."""
    from PIL import Image, ImageOps

    width, height = image.size
    if mode == "edge":
        row = image.crop((0, 0, width, 1)) if side == "top" else image.crop((0, height - 1, width, height))
        return row.resize((width, size))
    band = min(band or size, height)
    source = image.crop((0, 0, width, band)) if side == "top" else image.crop((0, height - band, width, height))
    flipped = ImageOps.flip(source)
    out = Image.new(image.mode, (width, size))
    filled, use_flipped = 0, True
    while filled < size:  # xen kẽ bản lật và bản thuận, tính từ mép ảnh ra ngoài
        piece = flipped if use_flipped else source
        take = min(band, size - filled)
        if side == "bottom":
            out.paste(piece.crop((0, 0, width, take)), (0, filled))
        else:
            out.paste(piece.crop((0, band - take, width, band)), (0, size - filled - take))
        filled += take
        use_flipped = not use_flipped
    return out


def prepare_image(source: Path, item: dict, work: Path, window: tuple[int, int]) -> tuple[Path, list[str]]:
    """Đệm và phóng ảnh khi cần. Trả về ảnh đưa vào khung và ghi chú những gì đã làm."""
    pad = str(item.get("pad") or "none").lower()
    if pad not in ("none", "top", "bottom", "both"):
        raise SystemExit(f'"pad" chỉ nhận none, top, bottom hoặc both (đang là "{pad}").')
    try:
        from PIL import Image, ImageFilter
    except ImportError:
        if pad != "none":
            raise SystemExit("Cần Pillow để đệm ảnh: python3 -m pip install pillow")
        return source, ["không có Pillow nên chưa kiểm tra kích thước ảnh"]

    image = Image.open(source)
    image.load()
    if image.mode not in ("RGB", "RGBA"):
        image = image.convert("RGBA" if "transparency" in image.info or "A" in image.getbands() else "RGB")
    frame_w, frame_h = window
    width, height = image.size
    notes = [f"ảnh gốc {width}×{height}"]
    changed = False

    if pad != "none":
        extra = round(width * frame_h / frame_w) - height
        if extra <= 0:
            notes.append("ảnh không rộng hơn ô ảnh nên không đệm")
        else:
            mode = str(item.get("pad_mode") or "reflect").lower()
            if mode not in ("reflect", "edge"):
                raise SystemExit(f'"pad_mode" chỉ nhận reflect hoặc edge (đang là "{mode}").')
            band = int(item.get("pad_band") or 0)
            top = extra // 2 if pad == "both" else extra if pad == "top" else 0
            bottom = extra - top
            canvas = Image.new(image.mode, (width, height + extra))
            canvas.paste(image, (0, top))
            if top:
                canvas.paste(strip_band(image, top, "top", mode, band), (0, 0))
            if bottom:
                canvas.paste(strip_band(image, bottom, "bottom", mode, band), (0, top + height))
            image, changed = canvas, True
            width, height = image.size
            notes.append(f"đệm kiểu {mode}: thêm {top}px trên, {bottom}px dưới")

    scale = max(frame_w / width, frame_h / height)
    cut_x = (width - frame_w / scale) / 2
    cut_y = (height - frame_h / scale) / 2
    if cut_x >= 1:
        notes.append(f"căn giữa thì khung cắt {cut_x:.0f}px mỗi bên trái phải ({cut_x / width:.1%} chiều ngang)")
    if cut_y >= 1:
        notes.append(f"căn giữa thì khung cắt {cut_y:.0f}px mỗi phía trên dưới ({cut_y / height:.1%} chiều dọc)")

    enlarge = scale * 2  # khung xuất gấp đôi: 2160 × 2160
    if enlarge > 1.25 and item.get("upscale", True):
        image = image.resize((round(width * enlarge), round(height * enlarge)), Image.LANCZOS)
        image = image.filter(ImageFilter.UnsharpMask(radius=2, percent=45, threshold=2))
        changed = True
        notes.append(f"ảnh nhỏ, đã phóng {enlarge:.2f} lần cho đủ khổ xuất (xem kỹ độ nét)")
    elif enlarge > 1.25:
        notes.append(f"ảnh nhỏ: khung sẽ phóng {enlarge:.2f} lần, dễ mờ")

    if not changed:
        return source, notes
    work.mkdir(parents=True, exist_ok=True)
    if image.mode == "RGBA" or source.suffix.lower() == ".png":
        target = work / "anh.png"
        image.save(target)
    else:
        target = work / "anh.jpg"
        image.save(target, quality=95, subsampling=0)
    return target, notes


def measure(poster: Path, chrome: Path | None) -> list[str] | None:
    """Các dòng tiêu đề đúng như Chrome dàn trên poster, sau khi frame.js đã chạy."""
    if chrome is None:
        return None
    probe = poster.with_name("do-dong.html")
    probe.write_text(
        poster.read_text(encoding="utf-8").replace("</body>", MEASURE + "\n</body>", 1), encoding="utf-8"
    )
    try:
        result = subprocess.run(
            [str(chrome), "--headless", "--disable-gpu", "--hide-scrollbars", "--window-size=1080,1080",
             "--virtual-time-budget=4000", "--dump-dom", probe.as_uri()],
            capture_output=True, text=True, timeout=90,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    finally:
        probe.unlink(missing_ok=True)
    found = re.search(r'data-lines="([^"]*)"', result.stdout)
    try:
        return json.loads(html.unescape(found.group(1))) if found else None
    except ValueError:
        return None


def check_title(raw: str, lines: list[str] | None) -> list[str]:
    if lines is None:
        return ["Lưu ý: không đo được dòng chữ, mở PNG để kiểm tra tiêu đề."]
    manual = title_lines(raw)
    want = " ".join(manual).split()
    got = " ".join(lines).split()
    if got == want:
        notes = []
        if len(manual) > 1 and lines != manual:
            notes.append("Lưu ý: tiêu đề tràn nên khung bỏ ngắt dòng tay và tự dàn lại.")
        if len(lines) > 1 and len(lines[-1].split()) == 1:
            notes.append("Lưu ý: dòng cuối chỉ có một từ. Ngắt dòng lại bằng | cho các dòng dài gần bằng nhau.")
        return notes
    kept = len(got)
    if 0 < kept < len(want) and got[:-1] == want[: kept - 1] and got[-1].rstrip(TRAILING) == want[kept - 1].rstrip(TRAILING):
        lost = " ".join(want[kept:])
        return [f'CẢNH BÁO: tiêu đề bị cắt, mất phần cuối "{lost}". Rút gọn tiêu đề rồi dựng lại.']
    return ["CẢNH BÁO: chữ trên poster khác tiêu đề trong file kê. Mở PNG để kiểm tra."]


def run_render(render_py: Path, title: str, image: Path, job: Path, name: str, item: dict, manifest: dict, index: int) -> Path:
    command = [sys.executable, str(render_py), "--title", title, "--image", str(image), "--dir", str(job), "--name", name]
    label = item.get("nhan") or manifest.get("nhan")
    if label:
        command += ["--nhan", str(label)]
    if item.get("crop"):
        command += ["--crop", str(item["crop"])]
    if item.get("hl"):
        command += ["--hl", str(item["hl"])]
    number = item.get("so", manifest.get("so"))
    if number:
        command += ["--so", f"{index:02d}" if number is True else str(number)]
    result = subprocess.run(command, capture_output=True, text=True)
    png = next(iter(sorted((job / "export").glob("*.png"))), None)
    if result.returncode != 0 or png is None:
        tail = "\n".join((result.stderr or result.stdout).strip().splitlines()[-6:])
        raise SystemExit(f"render.py không xuất được poster {name}:\n{tail}")
    return png


def main() -> None:
    parser = argparse.ArgumentParser(description="Dựng bộ poster tin từ file kê và gom PNG đánh số vào một thư mục.")
    parser.add_argument("manifest", type=Path, help="File kê JSON")
    parser.add_argument("--only", help="Chỉ dựng lại các số thứ tự này, ví dụ 2 hoặc 2,3")
    parser.add_argument("--date", help="Ngày trong tên thư mục. Mặc định là hôm nay")
    args = parser.parse_args()

    manifest_path = args.manifest.expanduser().resolve()
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise SystemExit(f"Không đọc được file kê: {error}")
    posters = manifest.get("posters") or []
    if not posters:
        raise SystemExit('File kê chưa có mục nào trong "posters".')
    only = parse_only(args.only, len(posters))

    jobs = []
    for index, item in enumerate(posters, start=1):
        title = str(item.get("title") or "").strip()
        if not title:
            raise SystemExit(f"Mục {index} thiếu tiêu đề.")
        name = f"{index:02d}-{slugify(str(item.get('slug') or title))}"
        image = Path(str(item.get("image") or "")).expanduser()
        if not image.is_absolute():
            image = manifest_path.parent / image
        if index in only and not image.is_file():
            raise SystemExit(f"Mục {index}: không thấy ảnh {image}")
        jobs.append((index, item, title, name, image))

    date = args.date or manifest.get("date") or datetime.date.today().isoformat()
    set_dir = REPO / "outputs" / f"{date}-{slugify(str(manifest.get('set') or 'bo-poster'), 8)}"
    render_py = find_render()
    window = photo_window(render_py.parent.parent)
    chrome = find_chrome(render_py)
    work = set_dir / ".work"
    shutil.rmtree(work, ignore_errors=True)
    (set_dir / "source").mkdir(parents=True, exist_ok=True)

    warnings = 0
    for index, item, title, name, image in jobs:
        if index not in only:
            continue
        prepared, image_notes = prepare_image(image, item, work / "anh" / name, window)
        png = run_render(render_py, title, prepared, work / name, name, item, manifest, index)
        for old in set_dir.glob(f"{index:02d}-*.png"):
            old.unlink()
        for old in (set_dir / "source").glob(f"{index:02d}-*"):
            if old.is_dir():
                shutil.rmtree(old)
        shutil.move(str(png), str(set_dir / f"{name}.png"))
        shutil.move(str(work / name / "source"), str(set_dir / "source" / name))

        lines = measure(set_dir / "source" / name / "poster.html", chrome)
        title_notes = check_title(title, lines)
        warnings += sum(note.startswith("CẢNH BÁO") for note in title_notes)
        print(f"{name}.png")
        if lines:
            print("   tiêu đề: " + " / ".join(line.upper() for line in lines))
        print("   ảnh: " + " · ".join(image_notes))
        for note in title_notes:
            print("   " + note)
    shutil.rmtree(work, ignore_errors=True)

    saved = {key: value for key, value in manifest.items() if key != "posters"}
    saved["date"] = date
    saved["posters"] = []
    for index, item, title, name, image in jobs:
        entry = dict(item)
        kept = sorted((set_dir / "source" / name).glob("anh.*"))
        if kept:  # ảnh đã chuẩn bị nằm cạnh poster.html; dựng lại từ đây thì không đệm lần nữa
            entry["image"] = f"{name}/{kept[0].name}"
            done = {key: entry.pop(key) for key in PAD_KEYS if key in entry}
            if done:
                entry["prepared"] = done
        saved["posters"].append(entry)
    (set_dir / "source" / "posters.json").write_text(
        json.dumps(saved, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    print(f"Thư mục bộ poster: {set_dir}")
    if warnings:
        print(f"Còn {warnings} cảnh báo về tiêu đề. Sửa file kê rồi dựng lại bằng --only.")
    print("Mở từng PNG ra xem trước khi giao.")


if __name__ == "__main__":
    main()
