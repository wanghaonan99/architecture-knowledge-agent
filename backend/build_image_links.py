# -*- coding: utf-8 -*-
"""
图片关联构建脚本：为数据集建立 图/表格图片 与 条文/表格 的关联。

输入：
  - MinerU JSON（image/chart item 的 image_source + image_caption）
  - knowledge_dataset/GB50016_articles.json
  - knowledge_dataset/GB50016_tables.json
  - knowledge_dataset/GB50016_chunks.json

输出：
  - knowledge_dataset/GB50016_images.json   （图片注册表）
  - 更新 chunks.json：article chunk 增加 related_images，table chunk 增加 image
  - 更新 articles.json / tables.json：增加 related_images 字段

关联策略（按可靠性）：
  1. 编号引用匹配：条文说明文本中的「图N」引用 ↔ 图注编号（一对一）
  2. 相邻条文兜底：无编号图注 → 同章内向前最近的条文说明
  3. 条文说明 → 正文条文 编号传递（article_3.4.7_2 -> article_3.4.7）
  4. 表格图片：table item 的 image_source.path 直接挂到对应表格
"""

import json
import re
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

CONTENT_LIST_PATH = (
    BASE_DIR.parent
    / "mineru_test"
    / "output_full"
    / "GB50016"
    / "auto"
    / "GB50016_content_list_v2.json"
)

OUTPUT_DIR = BASE_DIR / "knowledge_dataset"

IMAGES_BASE = "images"


# ============================================================
# 工具
# ============================================================

def item_text(item):
    """提取 item 的文本（paragraph/title/image_caption 等）。"""
    content = item.get("content", {})

    if isinstance(content, str):
        return content.strip()

    if not isinstance(content, dict):
        return ""

    for key in [
        "paragraph_content",
        "title_content",
        "image_caption",
        "chart_caption",
    ]:
        value = content.get(key)

        if isinstance(value, str):
            return value.strip()

        if isinstance(value, list):
            texts = []

            for obj in value:
                if isinstance(obj, str):
                    texts.append(obj)
                elif isinstance(obj, dict):
                    t = obj.get("content") or obj.get("text") or ""
                    if t:
                        texts.append(str(t))

            if texts:
                return " ".join(texts).strip()

    return ""


def extract_figure_number(text):
    """从文本提取图号，如 图1 / 图13，兼容 "图 3"（编号与文字间有空格）。"""
    if not text:
        return None

    # 先去空格再匹配，兼容 OCR 的 "图 3 山形厂房"
    match = re.search(r"图\s*(\d{1,2})", text)

    if match:
        return "图" + match.group(1)

    return None


def text_mentions_figure(text, number):
    """条文文本是否显式引用某图号。"""
    if not text or not number:
        return False

    return bool(re.search(re.escape(number) + r"(?!\d)", text))


# ============================================================
# 1. 收集技术图（image / chart item）
# ============================================================

def collect_figures(data):
    figures = []

    for page_index, page in enumerate(data):
        if not isinstance(page, list):
            continue

        for item in page:
            if item.get("type") not in ("image", "chart"):
                continue

            content = item.get("content", {})

            if not isinstance(content, dict):
                continue

            source = content.get("image_source", {})

            if not isinstance(source, dict) or not source.get("path"):
                continue

            caption = item_text(item)

            figure = {
                "id": "figure_{}".format(len(figures) + 1),
                "number": extract_figure_number(caption),
                "caption": caption,
                "file": source["path"],
                "page": page_index + 1,
                "bbox": item.get("bbox", []),
                "kind": item.get("type"),
                "linked_articles": [],
                "chapter": "",
                "section": "",
            }

            figures.append(figure)

    return figures


# ============================================================
# 2. 收集表格图片（table item 的 image_source）
# ============================================================

def collect_table_images(data):
    table_images = []

    for page_index, page in enumerate(data):
        if not isinstance(page, list):
            continue

        for item in page:
            if item.get("type") != "table":
                continue

            content = item.get("content", {})

            if not isinstance(content, dict):
                continue

            source = content.get("image_source", {})

            if not isinstance(source, dict) or not source.get("path"):
                continue

            table_images.append({
                "file": source["path"],
                "page": page_index + 1,
            })

    return table_images


# ============================================================
# Main
# ============================================================

def main():

    print("=" * 60)
    print("GB50016 Image Link Builder")
    print("=" * 60)

    # --------------------------------------------------------
    # 读取
    # --------------------------------------------------------

    with open(CONTENT_LIST_PATH, "r", encoding="utf-8") as f:
        data = json.load(f)

    articles = json.load(
        open(OUTPUT_DIR / "GB50016_articles.json", encoding="utf-8")
    )

    tables = json.load(
        open(OUTPUT_DIR / "GB50016_tables.json", encoding="utf-8")
    )

    chunks = json.load(
        open(OUTPUT_DIR / "GB50016_chunks.json", encoding="utf-8")
    )

    # --------------------------------------------------------
    # 收集
    # --------------------------------------------------------

    figures = collect_figures(data)

    print(f"技术图（image/chart item）: {len(figures)}")

    # --------------------------------------------------------
    # 图 <-> 条文 关联
    # --------------------------------------------------------

    # 条文说明按页码排序，用于无编号图兜底
    explanations = sorted(
        [a for a in articles if a.get("kind") == "explanation"],
        key=lambda a: a.get("page") or 0,
    )

    # 图号 -> 引用它的条文说明
    for article in explanations:

        text = article.get("text", "")

        for m in re.finditer(r"图(\d{1,2})", text):

            number = "图" + m.group(1)

            for figure in figures:

                if figure["number"] != number:
                    continue

                if article["id"] not in figure["linked_articles"]:

                    figure["linked_articles"].append(article["id"])

    # 无编号图：优先同页条文说明，其次同章内向前找最近的
    for figure in figures:

        if figure["linked_articles"]:
            continue

        page = figure["page"]

        # 同页条文说明
        same_page = [
            a for a in explanations
            if (a.get("page") or 0) == page
        ]

        if same_page:

            figure["linked_articles"].append(same_page[-1]["id"])

            continue

        # 所在页之前最近的条文说明
        candidates = [
            a for a in explanations
            if (a.get("page") or 0) < page
        ]

        if candidates:

            nearest = candidates[-1]

            figure["linked_articles"].append(nearest["id"])

    # 传递到正文条文：article_X_Y -> article_X
    # 并填充章节信息
    article_by_id = {a["id"]: a for a in articles}

    for figure in figures:

        linked = list(figure["linked_articles"])

        for article_id in linked:

            # 去掉 occurrence 后缀（_2, _3...）得到正文条文 id
            base_id = re.sub(r"_\d+$", "", article_id)

            if base_id != article_id and base_id in article_by_id:

                if base_id not in figure["linked_articles"]:

                    figure["linked_articles"].append(base_id)

        # 章节信息（取第一个关联条文）
        for article_id in figure["linked_articles"]:

            article = article_by_id.get(article_id)

            if article:

                figure["chapter"] = article.get("chapter", "")
                figure["section"] = article.get("section", "")

                break

    # --------------------------------------------------------
    # 表格图片 -> 表格 关联
    # --------------------------------------------------------

    table_images = collect_table_images(data)

    # table item 的 image_source 按页面顺序对应表格（含续表同一页）
    # 以 tables.json 的 page 为锚点，把表格图片挂到合并后的逻辑表格
    table_image_by_page = {}

    for ti in table_images:

        table_image_by_page.setdefault(ti["page"], []).append(ti["file"])

    for table in tables:

        page = table.get("page")

        files = table_image_by_page.get(page, [])

        # 续表跨页时，page_end 页的图片也归入
        page_end = table.get("page_end")

        if page_end:

            files = files + table_image_by_page.get(page_end, [])

        table["image"] = files[0] if files else None

    # --------------------------------------------------------
    # 输出 GB50016_images.json
    # --------------------------------------------------------

    images_output = {
        "standard": "GB50016-2014",
        "edition": "2018年版",
        "document": "建筑设计防火规范 GB 50016-2014（2018年版）",
        "images_base": IMAGES_BASE,
        "figures": figures,
        "table_images_count": sum(
            1 for t in tables if t.get("image")
        ),
    }

    with open(
        OUTPUT_DIR / "GB50016_images.json",
        "w",
        encoding="utf-8",
    ) as f:

        json.dump(images_output, f, ensure_ascii=False, indent=2)

    print(f"表格图片关联: {images_output['table_images_count']} / {len(tables)} 个表格")

    # --------------------------------------------------------
    # 更新 chunks.json：related_images / image
    # --------------------------------------------------------

    figure_by_article = {}

    for figure in figures:

        for article_id in figure["linked_articles"]:

            figure_by_article.setdefault(article_id, []).append(figure)

    updated_chunk = 0

    for chunk in chunks:

        if chunk.get("type") == "article":

            related = figure_by_article.get(chunk["source_id"], [])

            if related:

                chunk["related_images"] = [
                    {
                        "file": fig["file"],
                        "caption": fig["caption"],
                        "number": fig["number"],
                    }
                    for fig in related
                ]

                updated_chunk += 1

        elif chunk.get("type") == "table":

            table = next(
                (t for t in tables if t["id"] == chunk["source_id"]),
                None,
            )

            if table and table.get("image"):

                chunk["image"] = table["image"]

                updated_chunk += 1

    with open(
        OUTPUT_DIR / "GB50016_chunks.json",
        "w",
        encoding="utf-8",
    ) as f:

        json.dump(chunks, f, ensure_ascii=False, indent=2)

    print(f"更新 chunk（挂图）: {updated_chunk}")

    # --------------------------------------------------------
    # 更新 articles.json / tables.json：related_images
    # --------------------------------------------------------

    for article in articles:

        related = figure_by_article.get(article["id"], [])

        if related:

            article["related_images"] = [
                {
                    "file": fig["file"],
                    "caption": fig["caption"],
                    "number": fig["number"],
                }
                for fig in related
            ]

    with open(
        OUTPUT_DIR / "GB50016_articles.json",
        "w",
        encoding="utf-8",
    ) as f:

        json.dump(articles, f, ensure_ascii=False, indent=2)

    with open(
        OUTPUT_DIR / "GB50016_tables.json",
        "w",
        encoding="utf-8",
    ) as f:

        json.dump(tables, f, ensure_ascii=False, indent=2)

    # --------------------------------------------------------
    # 摘要
    # --------------------------------------------------------

    print()
    print("=" * 60)
    print("图片关联完成")
    print("=" * 60)

    print(f"技术图总数      : {len(figures)}")

    linked = sum(1 for f in figures if f["linked_articles"])

    print(f"已关联条文      : {linked} / {len(figures)}")

    for figure in figures:

        print(
            f"  {figure['number'] or '无编号':<6} "
            f"p{figure['page']:<4} "
            f"{figure['caption'][:36]:<38} "
            f"-> {','.join(figure['linked_articles'])}"
        )


if __name__ == "__main__":
    main()
