from html import escape
from pathlib import Path
import re


def inline(value):
    value = escape(value, quote=True)
    return re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", value)


def parse(path):
    source = path.read_text(encoding="utf-8").strip()
    match = re.match(r"^---\s*\n(.*?)\n---\s*\n(.*)$", source, re.S)
    if not match:
        raise ValueError(f"理念文章缺少 front matter：{path}")
    metadata = {}
    for line in match.group(1).splitlines():
        key, separator, value = line.partition(":")
        if separator:
            metadata[key.strip()] = value.strip()
    for field in ("title", "subtitle", "eyebrow", "summary", "order"):
        if not metadata.get(field):
            raise ValueError(f"理念文章缺少 {field}：{path}")
    metadata["slug"] = path.stem
    metadata["order"] = int(metadata["order"])
    metadata["markdown"] = match.group(2).strip()
    return metadata


def render(markdown):
    lines = markdown.splitlines()
    blocks = []
    headings = []
    index = 0
    while index < len(lines):
        line = lines[index].strip()
        if not line:
            index += 1
            continue
        heading = re.match(r"^(##|###)\s+(.+)$", line)
        if heading:
            level = len(heading.group(1))
            title = heading.group(2).strip()
            anchor = f"section-{len(headings) + 1}"
            headings.append((anchor, title))
            blocks.append(f'<h{level} id="{anchor}">{inline(title)}</h{level}>')
            index += 1
            continue
        if line.startswith("> "):
            quote = []
            while index < len(lines) and lines[index].strip().startswith("> "):
                quote.append(lines[index].strip()[2:])
                index += 1
            blocks.append(f'<blockquote>{inline(" ".join(quote))}</blockquote>')
            continue
        if re.match(r"^-\s+", line):
            items = []
            while index < len(lines) and re.match(r"^-\s+", lines[index].strip()):
                items.append(re.sub(r"^-\s+", "", lines[index].strip()))
                index += 1
            blocks.append("<ul>" + "".join(f"<li>{inline(item)}</li>" for item in items) + "</ul>")
            continue
        if re.match(r"^\d+\.\s+", line):
            items = []
            while index < len(lines) and re.match(r"^\d+\.\s+", lines[index].strip()):
                items.append(re.sub(r"^\d+\.\s+", "", lines[index].strip()))
                index += 1
            blocks.append("<ol>" + "".join(f"<li>{inline(item)}</li>" for item in items) + "</ol>")
            continue
        paragraph = [line]
        index += 1
        while index < len(lines) and lines[index].strip() and not re.match(r"^(##|###|>|-|\d+\.)\s*", lines[index].strip()):
            paragraph.append(lines[index].strip())
            index += 1
        blocks.append(f'<p>{inline(" ".join(paragraph))}</p>')
    return "\n".join(blocks), headings


def load_articles(directory):
    paths = sorted(Path(directory).glob("*.md"))
    if not paths:
        raise ValueError("理念频道至少需要一篇 Markdown 文章")
    articles = []
    for path in paths:
        article = parse(path)
        article["body"], article["headings"] = render(article["markdown"])
        article["minutes"] = max(1, round(len(re.sub(r"\s+", "", article["markdown"])) / 400))
        articles.append(article)
    articles.sort(key=lambda article: article["order"])
    orders = [article["order"] for article in articles]
    slugs = [article["slug"] for article in articles]
    if len(set(orders)) != len(orders) or len(set(slugs)) != len(slugs):
        raise ValueError("理念文章的 order 和文件名必须唯一")
    return articles
