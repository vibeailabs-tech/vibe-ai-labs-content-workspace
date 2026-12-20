#!/usr/bin/env python3
"""Tải ảnh ứng viên cho poster từ link nguồn.

- Link bài X / Twitter (.../status/<id>): lấy ảnh và ảnh bìa video trong bài, kể cả bài
  được trích dẫn, rồi lấy tiếp ảnh chia sẻ của tối đa 2 link trong bài.
- Link trang web: lấy ảnh chia sẻ của trang (og:image, twitter:image).
- Link trỏ thẳng tới file ảnh: tải file đó.

Script chỉ tải và báo kích thước. Chọn ảnh nào là việc của người chạy: mở ảnh ra xem.

Cách dùng:
    python3 find_image.py <url> [<url> ...] [--prefix ten-ngan] [--out thu-muc] [--no-follow]

Cần có curl. Có Pillow thì báo thêm kích thước ảnh.
"""

from __future__ import annotations

import argparse
import html
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from urllib.parse import urljoin, urlparse

UA = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0 Safari/537.36"
)
TWEET = re.compile(r"https?://(?:www\.|mobile\.)?(?:x|twitter)\.com/[^/]+/status/(\d+)")
X_HOST = re.compile(r"https?://(?:[\w.-]+\.)?(?:x|twitter|t)\.com?/", re.I)
META = re.compile(r"<meta\b[^>]*>", re.I)
ATTR = re.compile(r"([\w:-]+)\s*=\s*(?:\"([^\"]*)\"|'([^']*)')")
REFRESH = re.compile(r"http-equiv=[\"']?refresh[\"']?[^>]*url=([^\"'>\s]+)", re.I)
SIZE_SUFFIX = re.compile(r"-\d{2,5}x\d{2,5}(\.\w{3,4})(?=$|\?)")
IMAGE_KEYS = ("og:image", "og:image:secure_url", "og:image:url", "twitter:image", "twitter:image:src")
MAGIC = [
    (b"\xff\xd8\xff", ".jpg"),
    (b"\x89PNG\r\n\x1a\n", ".png"),
    (b"GIF8", ".gif"),
]


def fetch(url: str, dest: Path) -> tuple[str, str]:
    """Tải url về dest. Trả về (url cuối sau chuyển hướng, content-type)."""
    result = subprocess.run(
        ["curl", "-sSL", "--max-time", "40", "-A", UA, "-o", str(dest),
         "-w", "%{url_effective}\n%{content_type}\n%{http_code}", url],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or f"curl lỗi {result.returncode}")
    final, content_type, code = (result.stdout.split("\n") + ["", "", ""])[:3]
    if not code.startswith("2"):
        raise RuntimeError(f"HTTP {code}")
    return final or url, content_type.split(";")[0].strip().lower()


def image_suffix(path: Path) -> str | None:
    """Đuôi file nếu nội dung đúng là ảnh, không thì None."""
    head = path.read_bytes()[:16]
    for magic, suffix in MAGIC:
        if head.startswith(magic):
            return suffix
    if head[:4] == b"RIFF" and head[8:12] == b"WEBP":
        return ".webp"
    if head[4:12] in (b"ftypavif", b"ftypavis"):
        return ".avif"
    return None


def image_size(path: Path) -> str:
    try:
        from PIL import Image

        with Image.open(path) as image:
            width, height = image.size
        return f"{width}x{height} (tỉ lệ {width / height:.2f})"
    except Exception:
        return "không đọc được kích thước"


class Collector:
    def __init__(self, out: Path, prefix: str | None):
        self.out = out
        self.prefix = prefix
        self.seen: set[str] = set()
        self.saved: list[Path] = []

    def save(self, urls: list[str], name: str, note: str) -> bool:
        """Thử lần lượt các url của cùng một ảnh (bản lớn trước), lưu bản đầu tiên tải được."""
        for url in urls:
            key = url.split("?")[0]
            if key in self.seen:
                return False
            temp = self.out / ".tai-ve"
            try:
                fetch(url, temp)
            except RuntimeError:
                continue
            suffix = image_suffix(temp)
            if not suffix:
                temp.unlink(missing_ok=True)
                continue
            self.seen.update(u.split("?")[0] for u in urls)
            base = self.prefix or name
            index = 1
            while (self.out / f"{base}-{index}{suffix}").exists():
                index += 1
            target = self.out / f"{base}-{index}{suffix}"
            temp.replace(target)
            self.saved.append(target)
            print(f"  [{len(self.saved)}] {target}")
            print(f"      {image_size(target)} · {note}")
            print(f"      {url}")
            return True
        return False


def site_name(url: str) -> str:
    labels = [part for part in (urlparse(url).hostname or "trang").split(".") if part != "www"]
    return "-".join(labels[:-1] or labels)


def links_in(data: object, found: list[str]) -> None:
    if isinstance(data, dict):
        for key, value in data.items():
            if key == "expanded_url" and isinstance(value, str) and not X_HOST.match(value):
                if value not in found:
                    found.append(value)
            else:
                links_in(value, found)
    elif isinstance(data, list):
        for value in data:
            links_in(value, found)


def from_tweet(tweet_id: str, collector: Collector, follow: bool) -> None:
    temp = collector.out / ".bai-x.json"
    fetch(f"https://cdn.syndication.twimg.com/tweet-result?id={tweet_id}&token=a&lang=en", temp)
    data = json.loads(temp.read_text(encoding="utf-8") or "{}")
    temp.unlink(missing_ok=True)
    if not data.get("user"):
        raise RuntimeError("X không trả dữ liệu bài đăng (bài bị xoá, bị giới hạn hoặc sai link)")
    handle = data["user"].get("screen_name", "x")
    text = " ".join(html.unescape(data.get("text") or "").split())
    print(f"Bài X của @{handle}: {text[:240]}")
    name = f"x-{handle.lower()}"
    for label, tweet in (("bài", data), ("bài được trích dẫn", data.get("quoted_tweet") or {})):
        author = (tweet.get("user") or {}).get("screen_name", handle)
        for media in tweet.get("mediaDetails") or []:
            url = media.get("media_url_https")
            if not url:
                continue
            if media.get("type") == "photo":
                collector.save([f"{url}?name=orig", f"{url}?name=large", url], name, f"ảnh trong {label} của @{author}")
            else:
                collector.save([url], name, f"ảnh bìa video trong {label} của @{author} (một khung hình, thường kém hơn ảnh bìa blog)")
    links: list[str] = []
    links_in(data, links)
    for link in links:
        print(f"  link trong bài: {link}")
    if follow:
        for link in links[:2]:
            try:
                from_page(link, collector)
            except RuntimeError as error:
                print(f"  không lấy được ảnh từ {link}: {error}")


def from_page(url: str, collector: Collector, depth: int = 0) -> None:
    temp = collector.out / ".trang"
    final, content_type = fetch(url, temp)
    if content_type.startswith("image/") or image_suffix(temp):
        temp.unlink(missing_ok=True)
        collector.save([url], site_name(final), "file ảnh")
        return
    text = temp.read_text(encoding="utf-8", errors="replace")
    temp.unlink(missing_ok=True)
    refresh = REFRESH.search(text[:4000])
    if refresh and len(text) < 6000 and depth < 2:  # t.co và các trang chỉ để chuyển hướng
        from_page(urljoin(final, html.unescape(refresh.group(1))), collector, depth + 1)
        return
    title = re.search(r"<title[^>]*>(.*?)</title>", text, re.I | re.S)
    label = " ".join(html.unescape(title.group(1)).split()) if title else ""
    print(f"Trang: {label[:120]} ({final})")
    images: list[str] = []
    for tag in META.findall(text):
        attrs = {key.lower(): first or second for key, first, second in ATTR.findall(tag)}
        key = (attrs.get("property") or attrs.get("name") or "").lower()
        if key in IMAGE_KEYS and attrs.get("content"):
            image = urljoin(final, html.unescape(attrs["content"]))
            if image not in images:
                images.append(image)
    if not images:
        print("  trang không khai báo ảnh chia sẻ (og:image)")
    for image in images:
        variants = [image]
        if SIZE_SUFFIX.search(image):  # WordPress: ảnh-1024x583.png là bản thu nhỏ của ảnh.png
            variants.insert(0, SIZE_SUFFIX.sub(r"\1", image))
        collector.save(variants, site_name(final), f"ảnh chia sẻ của trang {urlparse(final).hostname}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Tải ảnh ứng viên từ bài X hoặc trang web.")
    parser.add_argument("urls", nargs="+", help="Link bài X, trang web hoặc file ảnh")
    parser.add_argument("--prefix", help="Tên ngắn đặt cho file tải về. Mặc định lấy theo nguồn")
    parser.add_argument("--out", type=Path, help="Thư mục lưu. Mặc định là thư mục tạm của hệ thống")
    parser.add_argument("--no-follow", action="store_true", help="Không lấy ảnh từ các link nằm trong bài X")
    args = parser.parse_args()

    out = (args.out or Path(tempfile.gettempdir()) / "titles-to-posters").expanduser().resolve()
    out.mkdir(parents=True, exist_ok=True)
    collector = Collector(out, args.prefix)
    for url in args.urls:
        tweet = TWEET.match(url)
        try:
            if tweet:
                from_tweet(tweet.group(1), collector, not args.no_follow)
            else:
                from_page(url, collector)
        except RuntimeError as error:
            print(f"Không lấy được {url}: {error}")
        except FileNotFoundError:
            print("Không thấy curl trên máy.", file=sys.stderr)
            return 2
    if not collector.saved:
        print("Không tải được ảnh nào. Thử link khác của cùng tin (blog, newsroom, trang sản phẩm).")
        return 1
    print(f"Đã tải {len(collector.saved)} ảnh vào {out}. Mở từng ảnh ra xem trước khi chọn.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
