from collections import Counter
from html import escape
from pathlib import Path
import json
import re
from urllib.parse import quote

from 文章 import load_articles

ROOT = Path(__file__).resolve().parent.parent
TEMPLATE_DIR = Path(__file__).resolve().parent / "新版模板"
SITE_DIR = ROOT / "新版"
PRODUCT_DIR = SITE_DIR / "装备"
ASSET_DIR = SITE_DIR / "资源"
ARTICLE_DIR = ROOT / "理念"
NOTES_DIR = SITE_DIR / "理念"
WISHLIST_DIR = SITE_DIR / "想入"
GAPS_FILE = ROOT / "装备缺口数据.json"
GAPS_DIR = SITE_DIR / "装备缺口"
GENERATED_MARK = "data-generated-gear-site"


def text(value):
    return escape(str(value or ""), quote=True)


def safe_url(value):
    value = str(value or "")
    return value if re.match(r"^https?://", value, re.I) else ""


def weight_label(item):
    value = str(item.get("weight", "")).strip()
    return f"{value} g" if value else "重量待补"


def weight_value(item):
    value = str(item.get("weight", "")).strip()
    try:
        float(value)
        return value
    except ValueError:
        return ""


def write_atomic(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(content, encoding="utf-8")
    temporary.replace(path)


def category_link(category, home_prefix=""):
    if not category:
        return f"{home_prefix}index.html#catalog"
    return f"{home_prefix}index.html?category={quote(category)}#catalog"


def header(data, categories, home_prefix, old_prefix, notes_prefix, wishlist_prefix):
    links = [("", "全部装备")] + [(category, category) for category in categories]
    navigation = "".join(
        f'<a href="{text(category_link(category, home_prefix))}" data-category-link="{text(category)}">{text(label)}</a>'
        for category, label in links
    )
    channels = f'<a class="channel-link" href="{notes_prefix}index.html">理念</a><a class="channel-link" href="{wishlist_prefix}index.html">想入清单</a><a class="channel-link" href="{home_prefix}装备缺口/index.html">装备缺口清单</a>'
    return f"""<div class="site-top"><div class="announcement">UL BACKPACKING · PERSONAL GEAR ARCHIVE</div>
<header class="site-header">
  <a class="brand" href="{home_prefix}index.html" aria-label="GEAR System home"><strong>GEAR System</strong></a>
  <nav class="category-nav" aria-label="装备分类">{channels}{navigation}</nav>
  <div class="header-actions"><a href="{home_prefix}index.html#search" data-search-toggle>Search</a><a href="{old_prefix}山行装备库.html">维护旧版 ↗</a></div>
  <details class="menu-toggle" id="site-menu"><summary aria-label="网站菜单" aria-controls="mobile-menu" aria-expanded="false"><span class="menu-open-label">Menu</span><span class="menu-close-label">Close</span></summary><div class="mobile-menu" id="mobile-menu"><div class="mobile-menu-inner"><nav class="mobile-category-nav" aria-label="移动端装备分类">{channels}{navigation}</nav><div class="mobile-menu-actions"><a href="{home_prefix}index.html#search" data-search-toggle>Search / 搜索装备</a><a href="{old_prefix}山行装备库.html">维护旧版 ↗</a></div></div></div></details>
</header></div><script src="{home_prefix}资源/菜单.js" defer></script>"""


def footer(data, home_prefix, old_prefix, notes_prefix, wishlist_prefix):
    return f"""<footer class="site-footer">
  <p>山行装备库<br>{len(data)} 件个人徒步与露营装备</p>
  <nav aria-label="页脚导航"><a href="{home_prefix}index.html">全部装备</a><a href="{notes_prefix}index.html">理念频道</a><a href="{wishlist_prefix}index.html">想入清单</a><a href="{home_prefix}装备缺口/index.html">装备缺口清单</a><a href="{old_prefix}山行装备库.html">旧版与库存维护 ↗</a></nav>
  <p class="footer-note">重量与参数以条目备注为准<br>照片用于识别款式，配色与年份以实物为准</p>
</footer>"""


def card(item, index, image_prefix, href_prefix):
    name = text(item["name"])
    href = f'{href_prefix}{item["id"]}.html'
    badge = '<span class="wish-badge">尚未拥有</span>' if item.get("owned") is False else ""
    if item.get("img"):
        photo = f'<span class="product-image"><img src="{text(image_prefix + item["thumb"])}" alt="{name} 产品照片" loading="lazy" decoding="async">{badge}</span>'
    else:
        photo = f'<span class="product-image"><span class="product-placeholder">PHOTO TO COME</span>{badge}</span>'
    type_label = text(item["productType"]) + " · " if item.get("productType") else ""
    search = " ".join(str(item.get(key, "")) for key in ("name", "cat", "productType", "note", "qty", "reason", "priority", "status"))
    return f"""<article class="product-card" data-product data-category="{text(item["cat"])}" data-name="{name}" data-search="{text(search)}" data-weight="{text(weight_value(item))}" data-order="{index}">
  <a href="{text(href)}" aria-label="查看 {name} 详情">{photo}<div class="product-meta"><h3>{name}</h3><p>{type_label}{text(weight_label(item))}</p></div></a>
</article>"""


def index_page(data, categories, articles):
    groups = []
    for category in categories:
        entries = [(index, item) for index, item in enumerate(data) if item["cat"] == category]
        cards = "\n".join(card(item, index, "../", "装备/") for index, item in entries)
        groups.append(f"""<section class="category-section" data-category-section data-category="{text(category)}">
  <header class="section-heading"><h2>{text(category)}</h2><span data-section-count>{len(entries):02d} ITEMS</span></header>
  <div class="product-grid" data-grid>{cards}</div>
</section>""")
    options = '<option value="">全部分类</option>' + "".join(
        f'<option value="{text(category)}">{text(category)}</option>' for category in categories
    )
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="description" content="个人轻量徒步与露营装备档案"><title>山行装备库 · Gear Archive</title><link rel="stylesheet" href="资源/样式.css"></head>
<body {GENERATED_MARK}>
{header(data, categories, "", "../", "理念/", "想入/")}
<main class="page">
  <section class="collection-intro" aria-labelledby="collection-title"><div class="spacer"></div><div class="viewing"><p>Viewing:</p><h1><span id="collection-title">全部装备<sup>{len(data)}</sup></span></h1></div><p class="collection-copy">为轻量徒步与露营整理的个人装备档案。按用途浏览，查看每件装备的重量、规格与使用备注；照片、原清单重量和实物状态分开记录。</p></section>
  <section class="catalog" id="catalog" data-catalog aria-label="装备目录">
    <div class="catalog-tools" id="search-panel" hidden><div class="search-field"><input id="search" type="search" placeholder="搜索装备、品牌或参数（快捷键 /）" aria-label="搜索装备"><button class="search-close" id="search-close" type="button" aria-label="关闭搜索">Close</button></div><select id="category" aria-label="按分类筛选">{options}</select><select id="sort" aria-label="装备排序"><option value="default">默认排序</option><option value="weight-asc">重量：轻到重</option><option value="weight-desc">重量：重到轻</option><option value="name">按名称排序</option></select></div>
    <div class="catalog-status"><p id="result-count" aria-live="polite">{len(data)} 件装备 · {len(categories)} 个分类</p><button class="text-button" id="reset" type="button" hidden>清除筛选</button></div>
    {''.join(groups)}
    <p class="empty-result" id="empty-result" hidden>没有匹配的装备，请尝试其他关键词或清除筛选。</p>
  </section>
  <section class="philosophy-banner"><div><p class="eyebrow">FIELD NOTES / 理念频道</p><h2>装备之外，<br>还有为什么。</h2></div><div><p>记录我的装备取舍与轻量化徒步方法，也从 Ray Jardine 的系统中重新理解重量、技能、安全与自然。</p><a class="text-button" href="理念/index.html">阅读 {len(articles)} 篇文章 →</a></div></section>
</main>
{footer(data, "", "../", "理念/", "想入/")}
<script src="资源/目录.js"></script></body></html>"""


def facts(item):
    values = [("Weight", weight_label(item)), ("Quantity", item.get("qty") or "待补"), ("Category", item["cat"])]
    return '<dl class="product-facts">' + "".join(
        f'<div><dt>({label})</dt><dd>{text(value)}</dd></div>' for label, value in values
    ) + "</dl>"


def kit_parts(item):
    parts = item.get("parts", [])
    if not parts:
        return ""
    rows = "".join(
        f'<tr><th scope="row">{text(part.get("name"))}</th><td>{text(str(part.get("weight", "")) + " g" if str(part.get("weight", "")).strip() else "待称")}</td></tr>'
        for part in parts
    )
    return f'<section class="kit-details"><h2>套内单件重量</h2><table><tbody>{rows}</tbody></table></section>'


def source_links(item):
    links = []
    source = safe_url(item.get("source"))
    credit = safe_url(item.get("credit"))
    if source:
        links.append(f'<a href="{text(source)}" target="_blank" rel="noopener">产品资料 ↗</a>')
    if credit:
        links.append(f'<a href="{text(credit)}" target="_blank" rel="noopener">照片来源 ↗</a>')
    return '<div class="source-links">' + "".join(links) + "</div>" if links else ""


def product_photo(item):
    name = text(item["name"])
    if not item.get("img"):
        return '<div class="product-placeholder">PHOTO TO COME</div><p class="image-caption">等待补充产品照片</p>'
    photos = [{"img": item["img"], "thumb": item["img"] if item.get("thumbSource") else item["thumb"], "caption": item.get("caption", "白底产品主图")}] + item.get("gallery", [])
    primary = photos[0]
    original = text("../../" + primary["img"])
    caption = text(primary["caption"])
    main = f"""<button class="product-photo" type="button" data-gallery-main data-zoom="{original}" data-name="{name}" data-caption="{caption}" aria-label="查看 {name} 高清原图"><img data-gallery-image src="{original}" alt="{name} · {caption}" decoding="async"><span class="zoom-hint">查看高清原图 ↗</span></button>"""
    controls = ""
    thumbnails = ""
    if len(photos) > 1:
        controls = f"""<div class="gallery-controls"><button type="button" data-gallery-prev aria-label="上一张产品图片">←</button><span data-gallery-status>01 / {len(photos):02d} · {caption}</span><button type="button" data-gallery-next aria-label="下一张产品图片">→</button></div>"""
        thumbnails = '<div class="gallery-thumbnails" role="group" aria-label="选择产品图片">' + "".join(
            f'<button type="button" data-gallery-thumb="{index}" data-src="{text("../../" + photo["img"])}" data-caption="{text(photo["caption"])}" aria-label="查看第 {index + 1} 张：{text(photo["caption"])}" aria-pressed="{str(index == 0).lower()}"><img src="{text("../../" + photo["thumb"])}" alt="" loading="lazy" decoding="async"></button>'
            for index, photo in enumerate(photos)
        ) + '</div>'
    return f"""<div class="product-gallery" data-gallery>{main}{controls}{thumbnails}</div><p class="image-caption"><span>PRODUCT PHOTOS</span><span>缩略图与原图分离</span></p>"""


def product_page(data, categories, index, item):
    previous = data[index - 1]
    following = data[(index + 1) % len(data)]
    related = [candidate for candidate in data if candidate["cat"] == item["cat"] and candidate["id"] != item["id"]][:4]
    related_html = ""
    if related:
        related_cards = "\n".join(card(candidate, data.index(candidate), "../../", "") for candidate in related)
        related_html = f'<section class="related"><h2>同类装备 / YOU MAY ALSO LIKE</h2><div class="product-grid">{related_cards}</div></section>'
    note = text(item.get("note") or "暂无补充说明。")
    viewer = ""
    if item.get("img"):
        viewer = """<dialog class="photo-viewer" id="photo-viewer" aria-labelledby="viewer-name"><div class="viewer-header"><strong id="viewer-name"></strong><div class="viewer-actions"><button id="viewer-prev" type="button" hidden>← 上一张</button><button id="viewer-next" type="button" hidden>下一张 →</button><button id="viewer-close" type="button">关闭</button></div></div><img id="viewer-photo" alt=""><p class="viewer-meta" id="viewer-meta"></p></dialog><script src="../资源/详情.js"></script>"""
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="description" content="{text(item['name'])} 装备参数与照片"><title>{text(item['name'])} · 山行装备库</title><link rel="stylesheet" href="../资源/样式.css"></head>
<body {GENERATED_MARK}>
{header(data, categories, "../", "../../", "../理念/", "../想入/")}
<main class="page">
  <article class="product-detail">
    {facts(item)}
    <section class="product-information"><p class="eyebrow">{text(item['cat'])} / GEAR ARCHIVE</p><h1>{text(item['name'])}</h1><div class="product-description"><p>{note}</p></div>{kit_parts(item)}{source_links(item)}</section>
    <div class="product-visual">{product_photo(item)}</div>
  </article>
  <nav class="product-pagination" aria-label="前后装备"><a href="{previous['id']}.html">← 上一件<span>{text(previous['name'])}</span></a><a href="{following['id']}.html">下一件 →<span>{text(following['name'])}</span></a></nav>
  {related_html}
</main>
{footer(data, "../", "../../", "../理念/", "../想入/")}
{viewer}</body></html>"""


def notes_index_page(data, categories, articles):
    entries = "".join(f"""<a class="note-card" href="{text(article['slug'])}.html">
  <span class="note-number">{article['order']:02d}<small>FIELD NOTE</small></span>
  <div><p class="eyebrow">{text(article['subtitle'])}</p><h2>{text(article['title'])}</h2></div>
  <div class="note-summary"><p>{text(article['summary'])}</p><span class="text-button">阅读全文 · 约 {article['minutes']} 分钟 →</span></div>
</a>""" for article in articles)
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="description" content="我的装备理念与轻量化徒步笔记"><title>理念频道 · 山行装备库</title><link rel="stylesheet" href="../资源/样式.css"></head>
<body {GENERATED_MARK}>
{header(data, categories, "../", "../../", "", "../想入/")}
<main class="page notes-page">
  <nav class="breadcrumb" aria-label="面包屑"><a href="../index.html">HOME</a><span>/</span><span>FIELD NOTES</span></nav>
  <section class="notes-hero"><p class="eyebrow">FIELD NOTES / 理念频道</p><h1>装备之外，<br>还有为什么。</h1><p>记录我的装备取舍与轻量化徒步方法。从清单、身体和真实路线出发，也从 Ray Jardine 的思想中重新理解重量、技能、安全与自然。</p></section>
  <section class="notes-list" aria-label="理念文章">{entries}</section>
  <div class="notes-back"><a href="../index.html" class="text-button">返回装备库，查看清单 →</a></div>
</main>
{footer(data, "../", "../../", "", "../想入/")}</body></html>"""


def note_page(data, categories, articles, index, article):
    previous = articles[index - 1]
    following = articles[(index + 1) % len(articles)]
    toc = "".join(f'<a href="#{anchor}">{text(title)}</a>' for anchor, title in article["headings"])
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="description" content="{text(article['summary'])}"><title>{text(article['title'])} · 理念频道</title><link rel="stylesheet" href="../资源/样式.css"></head>
<body {GENERATED_MARK}>
{header(data, categories, "../", "../../", "", "../想入/")}
<main class="page article-page">
  <nav class="breadcrumb" aria-label="面包屑"><a href="../index.html">HOME</a><span>/</span><a href="index.html">理念频道</a><span>/</span><span>NOTE {article['order']:02d}</span></nav>
  <header class="article-hero"><p class="eyebrow">{text(article['eyebrow'])}</p><h1>{text(article['title'])}</h1><p class="article-deck">{text(article['summary'])}</p></header>
  <div class="article-layout">
    <aside class="article-toc"><p class="eyebrow">IN THIS NOTE</p><nav aria-label="文章目录">{toc}</nav><span>约 {article['minutes']} 分钟读完</span></aside>
    <article class="article-body">{article['body']}<footer class="article-end"><p>山行 / FIELD NOTES</p><a class="text-button" href="index.html">返回理念频道 ↑</a></footer></article>
  </div>
  <nav class="product-pagination" aria-label="前后文章"><a href="{text(previous['slug'])}.html">← 上一篇<span>{text(previous['title'])}</span></a><a href="{text(following['slug'])}.html">下一篇 →<span>{text(following['title'])}</span></a></nav>
</main>
{footer(data, "../", "../../", "", "../想入/")}</body></html>"""


def generate_notes(data, categories, articles):
    write_atomic(NOTES_DIR / "index.html", notes_index_page(data, categories, articles))
    expected = {"index.html"} | {f'{article["slug"]}.html' for article in articles}
    for path in NOTES_DIR.glob("*.html"):
        if path.name not in expected and GENERATED_MARK in path.read_text(encoding="utf-8"):
            path.unlink()
    for index, article in enumerate(articles):
        write_atomic(NOTES_DIR / f'{article["slug"]}.html', note_page(data, categories, articles, index, article))


def wishlist_index_page(data, categories, wishlist):
    wish_categories = list(dict.fromkeys(item["cat"] for item in wishlist))
    groups = []
    for category in wish_categories:
        entries = [(index, item) for index, item in enumerate(wishlist) if item["cat"] == category]
        cards = "\n".join(card(item, index, "../../", "") for index, item in entries)
        groups.append(f"""<section class="category-section" data-category-section data-category="{text(category)}"><header class="section-heading"><h2>{text(category)}</h2><span data-section-count>{len(entries):02d} ITEMS</span></header><div class="product-grid" data-grid>{cards}</div></section>""")
    options = '<option value="">全部分类</option>' + "".join(f'<option value="{text(category)}">{text(category)}</option>' for category in wish_categories)
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="description" content="尚未拥有但推荐、计划后续购买的装备清单"><title>想入清单 · 山行装备库</title><link rel="stylesheet" href="../资源/样式.css"></head>
<body {GENERATED_MARK}>
{header(data, categories, "../", "../../", "../理念/", "")}
<main class="page">
  <nav class="breadcrumb" aria-label="面包屑"><a href="../index.html">HOME</a><span>/</span><span>WISHLIST</span></nav>
  <section class="collection-intro" aria-labelledby="collection-title"><div class="spacer"></div><div class="viewing"><p>Viewing:</p><h1><span id="collection-title">想入清单<sup>{len(wishlist)}</sup></span></h1></div><p class="collection-copy">尚未拥有，但认可其设计并计划后续购买的候选装备。这里记录推荐理由和购买前提，不计入现有库存；真正入手后再移入装备库并补充实重与使用记录。</p></section>
  <section class="catalog" id="catalog" data-catalog aria-label="想入装备目录">
    <div class="catalog-tools" id="search-panel" hidden><div class="search-field"><input id="search" type="search" placeholder="搜索候选装备、推荐理由或参数（快捷键 /）" aria-label="搜索想入装备"><button class="search-close" id="search-close" type="button" aria-label="关闭搜索">Close</button></div><select id="category" aria-label="按分类筛选">{options}</select><select id="sort" aria-label="装备排序"><option value="default">默认排序</option><option value="weight-asc">重量：轻到重</option><option value="weight-desc">重量：重到轻</option><option value="name">按名称排序</option></select></div>
    <div class="catalog-status"><p id="result-count" aria-live="polite">{len(wishlist)} 件候选 · 均尚未拥有</p><button class="text-button" id="reset" type="button" hidden>清除筛选</button></div>
    {''.join(groups)}
    <p class="empty-result" id="empty-result" hidden>没有匹配的候选装备，请尝试其他关键词或清除筛选。</p>
  </section>
</main>
{footer(data, "../", "../../", "../理念/", "")}
<script src="../资源/目录.js"></script></body></html>"""


def wishlist_facts(item):
    values = [("Status", item.get("status", "尚未拥有")), ("Priority", item.get("priority", "候选")), ("Weight", weight_label(item)), ("Category", item["cat"])]
    return '<dl class="product-facts">' + "".join(f'<div><dt>({label})</dt><dd>{text(value)}</dd></div>' for label, value in values) + '</dl>'


def wishlist_page(data, categories, wishlist, index, item):
    previous = wishlist[index - 1]
    following = wishlist[(index + 1) % len(wishlist)]
    related = [candidate for candidate in wishlist if candidate["cat"] == item["cat"] and candidate["id"] != item["id"]][:4]
    related_html = ""
    if related:
        related_cards = "\n".join(card(candidate, wishlist.index(candidate), "../../", "") for candidate in related)
        related_html = f'<section class="related"><h2>同类候选 / MORE TO EXPLORE</h2><div class="product-grid">{related_cards}</div></section>'
    viewer = ""
    if item.get("img"):
        viewer = """<dialog class="photo-viewer" id="photo-viewer" aria-labelledby="viewer-name"><div class="viewer-header"><strong id="viewer-name"></strong><div class="viewer-actions"><button id="viewer-prev" type="button" hidden>← 上一张</button><button id="viewer-next" type="button" hidden>下一张 →</button><button id="viewer-close" type="button">关闭</button></div></div><img id="viewer-photo" alt=""><p class="viewer-meta" id="viewer-meta"></p></dialog><script src="../资源/详情.js"></script>"""
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="description" content="{text(item['name'])}：尚未拥有的推荐候选装备"><title>{text(item['name'])} · 想入清单</title><link rel="stylesheet" href="../资源/样式.css"></head>
<body {GENERATED_MARK}>
{header(data, categories, "../", "../../", "../理念/", "")}
<main class="page">
  <article class="product-detail">
    {wishlist_facts(item)}
    <section class="product-information"><p class="eyebrow">NOT OWNED / FUTURE GEAR</p><h1>{text(item['name'])}</h1><div class="product-description"><p>{text(item.get('note'))}</p></div><section class="purchase-notes"><h2>为什么推荐</h2><p>{text(item.get('reason'))}</p><h2>购买前确认</h2><p>{text(item.get('consider'))}</p></section>{source_links(item)}</section>
    <div class="product-visual">{product_photo(item)}</div>
  </article>
  <nav class="product-pagination" aria-label="前后候选"><a href="{previous['id']}.html">← 上一项<span>{text(previous['name'])}</span></a><a href="{following['id']}.html">下一项 →<span>{text(following['name'])}</span></a></nav>
  {related_html}
</main>
{footer(data, "../", "../../", "../理念/", "")}
{viewer}</body></html>"""


def generate_wishlist(data, categories, wishlist):
    if not wishlist:
        raise ValueError("想入清单为空，不生成频道")
    for item in wishlist:
        if item.get("owned") is not False:
            raise ValueError(f'想入清单条目必须标记 "owned": false：{item.get("id", item.get("name"))}')
    write_atomic(WISHLIST_DIR / "index.html", wishlist_index_page(data, categories, wishlist))
    expected = {"index.html"} | {f'{item["id"]}.html' for item in wishlist}
    for path in WISHLIST_DIR.glob("*.html"):
        if path.name not in expected and GENERATED_MARK in path.read_text(encoding="utf-8"):
            path.unlink()
    for index, item in enumerate(wishlist):
        write_atomic(WISHLIST_DIR / f'{item["id"]}.html', wishlist_page(data, categories, wishlist, index, item))


def gaps_page(data, categories, gaps):
    items = "".join(f"<li>{text(gap.strip())}</li>" for gap in gaps)
    content = f'<ul aria-label="待补装备">{items}</ul>' if items else "<p>目前没有已记录的装备缺口。</p>"
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>装备缺口清单 · 山行装备库</title><link rel="stylesheet" href="../资源/样式.css"></head>
<body {GENERATED_MARK}>
{header(data, categories, "../", "../../", "../理念/", "../想入/")}
<main class="page notes-page">
  <nav class="breadcrumb" aria-label="面包屑"><a href="../index.html">全部装备</a><span>/</span><span>装备缺口清单</span></nav>
  <header class="article-hero"><h1>装备缺口清单</h1></header>
  <div class="article-layout"><section class="article-body" aria-label="装备缺口">{content}</section></div>
</main>
{footer(data, "../", "../../", "../理念/", "../想入/")}
</body></html>"""


def generate_site(data, wishlist):
    if not data:
        raise ValueError("装备数据为空，不生成新版网站")
    categories = list(dict.fromkeys(item["cat"] for item in data))
    articles = load_articles(ARTICLE_DIR)
    gaps = json.loads(GAPS_FILE.read_text(encoding="utf-8"))
    if not isinstance(gaps, list) or any(not isinstance(gap, str) or not gap.strip() for gap in gaps):
        raise ValueError("装备缺口数据.json 必须是由非空品名组成的数组")
    write_atomic(GAPS_DIR / "index.html", gaps_page(data, categories, gaps))
    write_atomic(SITE_DIR / "index.html", index_page(data, categories, articles))
    for source, target in (("样式.css", "样式.css"), ("目录.js", "目录.js"), ("详情.js", "详情.js"), ("菜单.js", "菜单.js")):
        write_atomic(ASSET_DIR / target, (TEMPLATE_DIR / source).read_text(encoding="utf-8"))
    PRODUCT_DIR.mkdir(parents=True, exist_ok=True)
    expected = {f'{item["id"]}.html' for item in data}
    for path in PRODUCT_DIR.glob("*.html"):
        if path.name not in expected and GENERATED_MARK in path.read_text(encoding="utf-8"):
            path.unlink()
    counts = Counter()
    for index, item in enumerate(data):
        write_atomic(PRODUCT_DIR / f'{item["id"]}.html', product_page(data, categories, index, item))
        counts[item["cat"]] += 1
    generate_notes(data, categories, articles)
    generate_wishlist(data, categories, wishlist)
    return SITE_DIR, len(data), len(categories)


def main():
    from 维护 import load_data, load_wishlist, normalize, save_data, save_wishlist
    data = load_data()
    if normalize(data):
        save_data(data)
    wishlist = load_wishlist()
    if normalize(wishlist):
        save_wishlist(wishlist)
    site, products, categories = generate_site(data, wishlist)
    print(f"新版网站已生成：{products} 个详情页，{categories} 个分类，{len(wishlist)} 件想入候选")
    print(f"打开：{site.relative_to(ROOT) / 'index.html'}")


if __name__ == "__main__":
    main()
