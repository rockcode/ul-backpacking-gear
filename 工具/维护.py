from pathlib import Path
import argparse
import base64
import copy
import json
import re
import shutil
import subprocess
import uuid

from 生成新版 import generate_site

ROOT = Path(__file__).resolve().parent.parent
DATA_FILE = ROOT / "装备数据.js"
WISHLIST_FILE = ROOT / "心愿数据.js"
PAGE_FILE = ROOT / "山行装备库.html"
OUTPUT_FILE = ROOT / "输出" / "山行装备库-离线.html"
ORIGINAL_DIR = ROOT / "图片" / "原图"
THUMB_DIR = ROOT / "图片" / "缩略图"
PREFIX = "window.inventory = "
WISHLIST_PREFIX = "window.wishlist = "


def load_data(path=DATA_FILE, prefix=PREFIX):
    text = path.read_text().strip()
    if not text.startswith(prefix):
        raise ValueError(f"{path.name} 必须以 {prefix.strip()} 开头")
    payload = text[len(prefix):]
    if payload.endswith(";"):
        payload = payload[:-1]
    data = json.loads(payload)
    if not isinstance(data, list):
        raise ValueError(f"{path.name} 必须是数组")
    return data


def save_data(data, path=DATA_FILE, prefix=PREFIX):
    content = prefix + json.dumps(data, ensure_ascii=False, indent=2) + ";\n"
    temporary = path.with_suffix(".js.tmp")
    temporary.write_text(content)
    temporary.replace(path)


def load_wishlist():
    return load_data(WISHLIST_FILE, WISHLIST_PREFIX)


def save_wishlist(data):
    save_data(data, WISHLIST_FILE, WISHLIST_PREFIX)


def image_type(raw):
    if raw.startswith(b"\xff\xd8\xff"):
        return "jpg", "image/jpeg"
    if raw.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png", "image/png"
    if raw.startswith(b"RIFF") and raw[8:12] == b"WEBP":
        return "webp", "image/webp"
    raise ValueError("仅支持 JPG、PNG、WebP 图片")


def local_file(value):
    path = (ROOT / value).resolve()
    path.relative_to(ROOT.resolve())
    return path


def decode_data_url(value):
    header, payload = value.split(",", 1)
    raw = base64.b64decode(payload, validate=True)
    image_type(raw)
    return raw


def generate_thumbnail(original, thumbnail):
    magick = shutil.which("magick")
    if not magick:
        raise RuntimeError("未找到 ImageMagick，请先安装 magick 后再生成缩略图")
    subprocess.run([
        magick, str(original), "-background", "white", "-alpha", "remove",
        "-alpha", "off", "-resize", "480x480>", "-quality", "84", str(thumbnail)
    ], check=True)


def normalize(data):
    changed = False
    seen = set()
    ORIGINAL_DIR.mkdir(parents=True, exist_ok=True)
    THUMB_DIR.mkdir(parents=True, exist_ok=True)
    for index, item in enumerate(data, 1):
        if not isinstance(item, dict) or not item.get("name") or not item.get("cat"):
            raise ValueError(f"第 {index} 条装备缺少名称或分类")
        if not item.get("id"):
            item["id"] = "gear-" + str(uuid.uuid4())
            changed = True
        gear_id = item["id"]
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", gear_id):
            raise ValueError(f"装备 id 含不安全字符：{gear_id}")
        if gear_id in seen:
            raise ValueError(f"装备 id 重复：{gear_id}")
        seen.add(gear_id)
        gallery = item.get("gallery", [])
        if not isinstance(gallery, list):
            raise ValueError(f"装备 gallery 必须是数组：{gear_id}")
        if gallery and not item.get("img"):
            raise ValueError(f"多图装备必须先设置主图：{gear_id}")
        if not item.get("img"):
            if item.get("img") != "" or item.get("thumb") != "":
                item["img"] = ""
                item["thumb"] = ""
                changed = True
            continue
        original_is_data = item["img"].startswith("data:")
        if original_is_data:
            raw = decode_data_url(item["img"])
            extension, _ = image_type(raw)
            original = ORIGINAL_DIR / f"{gear_id}.{extension}"
            original.write_bytes(raw)
            item["img"] = original.relative_to(ROOT).as_posix()
            changed = True
        else:
            original = local_file(item["img"])
        if not original.is_file():
            raise FileNotFoundError(f"找不到原图：{original}")
        thumbnail_source = local_file(item["thumbSource"]) if item.get("thumbSource") else original
        thumbnail = THUMB_DIR / f"{gear_id}.jpg"
        if item.get("thumbSource") and thumbnail_source.stem.startswith(f"{gear_id}-"):
            source_thumbnail = THUMB_DIR / f"{thumbnail_source.stem}.jpg"
            if item.get("thumb") == source_thumbnail.relative_to(ROOT).as_posix():
                thumbnail = source_thumbnail
        expected_thumb = thumbnail.relative_to(ROOT).as_posix()
        thumb_is_data = item.get("thumb", "").startswith("data:")
        if item.get("thumb") != expected_thumb:
            item["thumb"] = expected_thumb
            changed = True
        if (original_is_data or thumb_is_data or not thumbnail.exists()
                or thumbnail.stat().st_mtime < thumbnail_source.stat().st_mtime):
            generate_thumbnail(thumbnail_source, thumbnail)
        for photo_index, photo in enumerate(gallery, 2):
            if not isinstance(photo, dict) or not photo.get("img"):
                raise ValueError(f"装备第 {photo_index} 张图片缺少 img：{gear_id}")
            original = local_file(photo["img"])
            if not original.is_file():
                raise FileNotFoundError(f"找不到画廊原图：{original}")
            thumbnail = THUMB_DIR / f"{original.stem}.jpg"
            expected_thumb = thumbnail.relative_to(ROOT).as_posix()
            if photo.get("thumb") != expected_thumb:
                photo["thumb"] = expected_thumb
                changed = True
            if not thumbnail.exists() or thumbnail.stat().st_mtime < original.stat().st_mtime:
                generate_thumbnail(original, thumbnail)
    return changed


def as_data_url(path):
    raw = path.read_bytes()
    _, mime = image_type(raw)
    return f"data:{mime};base64," + base64.b64encode(raw).decode()


def export_offline(data):
    embedded = copy.deepcopy(data)
    for item in embedded:
        if item.get("img"):
            item["img"] = as_data_url(local_file(item["img"]))
            item["thumb"] = as_data_url(local_file(item["thumb"]))
    inline = "<script>window.inventory = " + json.dumps(
        embedded, ensure_ascii=False, separators=(",", ":")
    ).replace("<", "\\u003c") + ";</script>"
    source = PAGE_FILE.read_text()
    tag = '<script src="装备数据.js"></script>'
    if source.count(tag) != 1:
        raise ValueError("维护版 HTML 中的装备数据.js 引用不唯一")
    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    temporary = OUTPUT_FILE.with_suffix(".html.tmp")
    temporary.write_text(source.replace(tag, inline, 1))
    temporary.replace(OUTPUT_FILE)


def main(*, offline=False):
    data = load_data()
    changed = normalize(data)
    if changed:
        save_data(data)
    if offline:
        export_offline(data)
    wishlist = load_wishlist()
    wishlist_changed = normalize(wishlist)
    if wishlist_changed:
        save_wishlist(wishlist)
    site, products, categories = generate_site(data, wishlist)
    photos = sum(bool(item.get("img")) for item in data)
    print(f"维护完成：{len(data)} 件装备，{photos} 张原图与独立缩略图")
    print("装备数据已更新" if changed else "装备数据无需更新")
    print(f"想入清单：{len(wishlist)} 件候选装备" + ("（数据已更新）" if wishlist_changed else ""))
    if offline:
        print(f"离线文件：{OUTPUT_FILE.relative_to(ROOT)}")
    print(f"新版网站：{site.relative_to(ROOT) / 'index.html'}（{products} 个详情页，{categories} 个分类）")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="维护装备数据并生成新版网站")
    parser.add_argument("--offline", action="store_true", help="同时更新离线版")
    args = parser.parse_args()
    main(offline=args.offline)
