import json
import re
from pathlib import Path
from html import unescape


# ============================================================
# 配置
# ============================================================

BASE_DIR = Path(__file__).resolve().parent

# 如果你的 json 不在这里，只需要修改这一行
CONTENT_LIST_PATH = (
    BASE_DIR.parent
    / "mineru_test"
    / "output_full"
    / "GB50016"
    / "auto"
    / "GB50016_content_list_v2.json"
)

OUTPUT_DIR = BASE_DIR / "knowledge_dataset"

STANDARD = "GB50016-2014"
EDITION = "2018年版"
STANDARD_NAME = "建筑设计防火规范"

DOCUMENT_NAME = f"{STANDARD_NAME} GB 50016-2014（{EDITION}）"


# ============================================================
# 基础工具
# ============================================================

def clean_text(text):
    """清理普通文本。"""
    if text is None:
        return ""

    text = str(text)

    text = unescape(text)

    # 去掉多余空白
    text = re.sub(r"\s+", " ", text)

    return text.strip()


def clean_multiline_text(text):
    """保留适当换行的文本清洗。"""
    if text is None:
        return ""

    text = unescape(str(text))

    lines = []

    for line in text.splitlines():
        line = re.sub(r"[ \t]+", " ", line).strip()

        if line:
            lines.append(line)

    return "\n".join(lines)


def normalize_number(text):
    """
    从文本中提取章节/条文/表格编号。

    例如：
    3.1.1
    表 3.1.1
    条文 3.1.1
    """
    if not text:
        return None

    match = re.search(r"(\d+(?:\.\d+)+)", text)

    if match:
        return match.group(1)

    return None


def extract_page(item, fallback=None):
    """
    尝试从 MinerU item 中获取页码。
    """

    # 常见情况
    for key in ["page_number", "page_idx", "page_id", "page"]:

        value = item.get(key)

        if value is not None:
            try:
                return int(value)
            except Exception:
                pass

    return fallback


# ============================================================
# MinerU 文本提取
# ============================================================

def extract_text_from_item(item):
    """
    从 MinerU 的 paragraph/title/list 等对象中提取文本。
    """

    content = item.get("content", {})

    if isinstance(content, str):
        return clean_text(content)

    if not isinstance(content, dict):
        return ""

    # MinerU 常见结构；本项目的 v2 JSON 使用 paragraph_content/title_content。
    for key in [
        "text",
        "content",
        "paragraph_content",
        "title_content",
        "list_content",
    ]:

        value = content.get(key)

        if isinstance(value, str):
            return clean_text(value)

        if isinstance(value, list):
            texts = []

            for obj in value:

                if isinstance(obj, str):
                    texts.append(obj)

                elif isinstance(obj, dict):
                    text = obj.get("content") or obj.get("text")

                    if text:
                        texts.append(str(text))

            return clean_text(" ".join(texts))

    return ""


def iter_mineru_items(pages):
    """
    展开 MinerU content_list_v2 的页面结构。

    本项目的 JSON 顶层是 466 个 page list，每个 page list 内部才是
    paragraph/title/table 等真正的内容对象。
    """

    for page_index, page in enumerate(pages):

        page_number = page_index + 1

        if isinstance(page, list):

            for item in page:

                if isinstance(item, dict):
                    yield page_index, page_number, item

        elif isinstance(page, dict):

            if isinstance(page.get("content_list"), list):

                page_number = extract_page(
                    page,
                    fallback=page_number
                )

                for item in page["content_list"]:

                    if isinstance(item, dict):
                        yield page_index, page_number, item

            else:

                page_number = extract_page(
                    page,
                    fallback=page_number
                )

                yield page_index, page_number, page


# ============================================================
# Table
# ============================================================

def extract_table_caption(table_item):
    """
    提取 MinerU:

    content:
        table_caption:
            [
                {
                    "type": "text",
                    "content": "表 3.1.1 生产的火灾危险性分类"
                }
            ]
    """

    content = table_item.get("content", {})

    if not isinstance(content, dict):
        return ""

    captions = content.get("table_caption", [])

    if isinstance(captions, str):
        return clean_text(captions)

    texts = []

    if isinstance(captions, list):

        for caption in captions:

            if isinstance(caption, str):
                texts.append(caption)

            elif isinstance(caption, dict):

                text = (
                    caption.get("content")
                    or caption.get("text")
                    or ""
                )

                if text:
                    texts.append(str(text))

    return clean_text(" ".join(texts))


def extract_table_html(table_item):
    """
    提取 MinerU table HTML。
    """

    content = table_item.get("content", {})

    if not isinstance(content, dict):
        return ""

    html = content.get("html", "")

    if not html:
        return ""

    return str(html).strip()


def extract_table_footnote(table_item):
    """
    提取表格脚注。
    """

    content = table_item.get("content", {})

    if not isinstance(content, dict):
        return ""

    footnotes = content.get("table_footnote", [])

    if isinstance(footnotes, str):
        return clean_multiline_text(footnotes)

    texts = []

    if isinstance(footnotes, list):

        for item in footnotes:

            if isinstance(item, str):
                texts.append(item)

            elif isinstance(item, dict):

                text = (
                    item.get("content")
                    or item.get("text")
                    or ""
                )

                if text:
                    texts.append(str(text))

    return clean_multiline_text("\n".join(texts))


def html_table_to_text(html):
    """
    将 HTML table 转成适合 RAG / Embedding 的纯文本。

    不追求完美还原 HTML，而是：
    1. 保留行列关系
    2. 尽量保留单元格内容
    3. 删除 HTML 标签
    """

    if not html:
        return ""

    html = unescape(html)

    # 提取 tr
    rows = re.findall(
        r"<tr[^>]*>(.*?)</tr>",
        html,
        flags=re.I | re.S
    )

    result = []

    for row in rows:

        # 提取 th / td
        cells = re.findall(
            r"<(?:td|th)[^>]*>(.*?)</(?:td|th)>",
            row,
            flags=re.I | re.S
        )

        cleaned_cells = []

        for cell in cells:

            # br -> 换行
            cell = re.sub(
                r"<br\s*/?>",
                "\n",
                cell,
                flags=re.I
            )

            # 去 HTML 标签
            cell = re.sub(
                r"<[^>]+>",
                "",
                cell
            )

            cell = unescape(cell)

            cell = re.sub(
                r"\s+",
                " ",
                cell
            ).strip()

            if cell:
                cleaned_cells.append(cell)
            else:
                cleaned_cells.append("")

        if cleaned_cells:
            result.append(" | ".join(cleaned_cells))

    # 如果 regex 没解析出 table
    # 再进行一次 fallback
    if not result:

        text = re.sub(
            r"<[^>]+>",
            " ",
            html
        )

        text = unescape(text)

        text = re.sub(
            r"\s+",
            " ",
            text
        ).strip()

        return text

    return "\n".join(result)


# ============================================================
# 章节识别
# ============================================================

CHAPTER_PATTERN = re.compile(
    r"^第([一二三四五六七八九十百]+)章\s+(.+)$"
)

# GB50016 正文章标题：一段数字编号 + 章名
# 例如： "1 总 则"、 "3 厂房和仓库"、 "4甲、乙、丙类液体、气体储罐(区)和可燃材料堆场"
# 负向前瞻排除两段/三段编号（小节、条文）
CHAPTER_NUM_PATTERN = re.compile(
    r"^(\d{1,2})(?![\d.])\s*(.+)$"
)

SECTION_PATTERN = re.compile(
    r"^(\d+\.\d+)(?![\d.])(?:\s*)([^\dA-Za-z].*)$"
)


def is_chapter_title(text):
    if not text:
        return False

    return bool(CHAPTER_PATTERN.match(text)) or bool(
        CHAPTER_NUM_PATTERN.match(text)
    )


def is_section_title(text):
    if not text:
        return False

    # 三段编号（条文）不视为小节标题
    if is_article_text(text):
        return False

    return bool(SECTION_PATTERN.match(text))


def extract_article_number(text):
    """
    从文本开头提取条文编号（三段式，如 3.1.1）。

    兼容 MinerU OCR 的编号变体：
    - "2.1.1 高层建筑 high-rise building"
    - "2. 1. 23 充实水柱"（数字间带空格）
    - "1.0.1为了预防建筑火灾…"（编号后无空格）
    """
    if not text:
        return None

    # 取开头的数字/点/空格前缀，去掉空格后按三段编号匹配
    match = re.match(r"^([\d.\s]{3,})", text)

    if not match:
        return None

    normalized = re.sub(r"\s+", "", match.group(1))

    number_match = re.match(r"^(\d+\.\d+\.\d+)", normalized)

    if number_match:
        return number_match.group(1)

    return None


def is_article_text(text):
    """
    判断是否为规范条文。

    GB50016 的条文通常：
    3.1.1 ...
    3.1.2 ...
    4.2.1 ...
    """
    return extract_article_number(text) is not None


# ============================================================
# Section
# ============================================================

def build_section_id(number):
    return f"section_{number}"


# ============================================================
# Article
# ============================================================

def build_article_id(number):
    return f"article_{number}"


# ============================================================
# Table
# ============================================================

def extract_table_number(caption):

    number = normalize_number(caption)

    return number


def build_table_id(number, index):

    if number:
        return f"table_{number}"

    return f"table_unknown_{index}"


# ============================================================
# Main
# ============================================================

def main():

    print("=" * 70)
    print("GB50016 Knowledge Dataset Builder")
    print("=" * 70)

    print(f"输入文件：{CONTENT_LIST_PATH}")

    if not CONTENT_LIST_PATH.exists():
        raise FileNotFoundError(
            f"\n找不到 MinerU JSON：\n{CONTENT_LIST_PATH}"
        )

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    # --------------------------------------------------------
    # 读取 JSON
    # --------------------------------------------------------

    with open(
        CONTENT_LIST_PATH,
        "r",
        encoding="utf-8"
    ) as f:

        data = json.load(f)

    print(
        f"JSON 顶层类型：{type(data).__name__}"
    )

    # MinerU 当前 JSON 通常可能是 list
    if isinstance(data, dict):

        # 尝试寻找 page / content_list
        if "pages" in data:
            pages = data["pages"]

        elif "content_list" in data:
            pages = data["content_list"]

        else:
            # 如果本身就是单页结构
            pages = [data]

    elif isinstance(data, list):

        pages = data

    else:
        raise ValueError(
            "无法识别 MinerU JSON 数据结构"
        )

    print(
        f"读取对象数量：{len(pages)}"
    )

    # --------------------------------------------------------
    # 统计
    # --------------------------------------------------------

    sections = []
    articles = []
    tables = []
    chunks = []

    current_chapter = ""
    current_section = ""

    current_section_number = None

    current_article = None

    # 条文说明模式：GB50016 第 173 页起为「条文说明」部分，
    # 其中的条文编号与正文重复，但内容是解释性文字
    explanation_mode = False

    # 当前正在累积的条文 id（用于把无编号子项段落合并进上一条文）
    pending_article_id = None

    # 防止重复
    section_map = {}
    article_map = {}
    article_occurrence_map = {}

    # 表格序号
    table_index = 0

    # 原始表格条目（MinerU 跨页大表会被拆成多个 item，
    # 例如 "表3.1.1" 在 p26、"续表3.1.1" 在 p27，需要按编号合并）
    raw_tables = []

    # --------------------------------------------------------
    # 遍历 MinerU
    # --------------------------------------------------------

    for page_index, page_number, item in iter_mineru_items(pages):

        item_type = item.get("type", "")

        page_number = extract_page(
            item,
            fallback=page_number
        )

        # ====================================================
        # TEXT / TITLE
        # ====================================================

        if item_type in {
            "title",
            "paragraph",
            "list"
        }:

            text = extract_text_from_item(item)

            if not text:
                continue

            # ------------------------------------------------
            # 条文说明模式切换
            # ------------------------------------------------
            # 规范正文中不会出现独立的「条文说明」标题；
            # 自该标题起，后续同编号条文均为条文说明内容。

            if item_type == "title" and text.strip() == "条文说明":

                explanation_mode = True

                pending_article_id = None

                continue

            # ------------------------------------------------
            # Chapter
            # ------------------------------------------------
            # 章标题只出现在 title 类型中，避免误判
            # （如条文子项段落 "1 厂房；"、前言 "1 为便于…"）。

            if item_type == "title" and is_chapter_title(text):

                match = (
                    CHAPTER_PATTERN.match(text)
                    or CHAPTER_NUM_PATTERN.match(text)
                )

                if match:

                    chapter_number = match.group(1)
                    chapter_name = match.group(2).strip()

                    current_chapter = (
                        f"第{chapter_number}章 {chapter_name}"
                    )

                    current_section = ""
                    current_section_number = None

                pending_article_id = None

                continue

            # ------------------------------------------------
            # Section
            # ------------------------------------------------
            # 小节标题多为 title 类型，但部分为 paragraph
            # （如 "4.1 一般规定"），因此不限定 item_type。
            # 名称首字符非数字/字母，避免误判
            # （如条文说明 "1.00h，其他建筑…"）。

            if is_section_title(text):

                match = SECTION_PATTERN.match(text)

                if match:

                    number = match.group(1)
                    name = match.group(2).strip()

                    current_section_number = number

                    current_section = (
                        f"{number} {name}"
                    )

                    section_id = build_section_id(
                        number
                    )

                    if section_id not in section_map:

                        section = {
                            "id": section_id,
                            "standard": STANDARD,
                            "edition": EDITION,
                            "name": current_section,
                            "number": number,
                            "chapter": current_chapter,
                            "page": page_number
                        }

                        section_map[
                            section_id
                        ] = section

                pending_article_id = None

                continue

            # ------------------------------------------------
            # Article
            # ------------------------------------------------

            article_number = extract_article_number(text)

            if article_number:

                base_article_id = build_article_id(
                    article_number
                )

                article_occurrence = (
                    article_occurrence_map.get(
                        base_article_id,
                        0
                    )
                    + 1
                )

                article_occurrence_map[
                    base_article_id
                ] = article_occurrence

                article_id = (
                    base_article_id
                    if article_occurrence == 1
                    else f"{base_article_id}_{article_occurrence}"
                )

                article = {
                    "id": article_id,
                    "standard": STANDARD,
                    "edition": EDITION,
                    "chapter": current_chapter,
                    "section": current_section,
                    "section_number": current_section_number,
                    "article": article_number,
                    "page": page_number,
                    "type": "article",
                    "kind": (
                        "explanation"
                        if explanation_mode
                        else "text"
                    ),
                    "text": text,
                    "related_tables": []
                }

                article_map[article_id] = article

                pending_article_id = article_id

                continue

            # ------------------------------------------------
            # 无编号段落：合并进上一条文
            # ------------------------------------------------
            # 例如条文 1.0.2 的子项 "1 厂房；"、"2 仓库；"，
            # 以及条文说明中连续的解释段落。
            # 排除表格标题（"表 3.1.1 …"）。

            if (
                item_type == "paragraph"
                and pending_article_id
                and pending_article_id in article_map
                and not re.match(
                    r"^表\s*[0-9A-Z]",
                    text
                )
            ):

                article_map[
                    pending_article_id
                ]["text"] += "\n" + text

                continue

        # ====================================================
        # TABLE
        # ====================================================

        if item_type == "table":

            table_index += 1

            caption = extract_table_caption(item)

            html = extract_table_html(item)

            footnote = extract_table_footnote(item)

            table_number = extract_table_number(
                caption
            )

            table_id = build_table_id(
                table_number,
                table_index
            )

            table_text = html_table_to_text(
                html
            )

            # ------------------------------------------------
            # 表格标题
            # ------------------------------------------------

            if caption:

                table_title = caption

            elif table_number:

                table_title = f"表 {table_number}"

            else:

                table_title = f"表格 {table_index}"

            # ------------------------------------------------
            # Table Text
            # ------------------------------------------------

            formatted_parts = []

            formatted_parts.append(
                f"【{table_title}】"
            )

            if table_text:

                formatted_parts.append(
                    table_text
                )

            if footnote:

                formatted_parts.append(
                    "【表格注】\n" + footnote
                )

            formatted_table_text = (
                "\n\n".join(formatted_parts)
            )

            table = {

                "id": table_id,

                "standard": STANDARD,

                "edition": EDITION,

                "chapter": current_chapter,

                "section": current_section,

                "section_number": current_section_number,

                "table": table_number,

                "caption": caption,

                "page": page_number,

                "type": "table",

                "text": formatted_table_text,

                "html": html,

                "footnote": footnote,

                "table_type": (
                    item.get("content", {})
                    .get("table_type")
                    if isinstance(
                        item.get("content"),
                        dict
                    )
                    else None
                ),

                "table_nest_level": (
                    item.get("content", {})
                    .get("table_nest_level")
                    if isinstance(
                        item.get("content"),
                        dict
                    )
                    else None
                ),

                "image_source": (
                    item.get("content", {})
                    .get("image_source", {})
                    if isinstance(
                        item.get("content"),
                        dict
                    )
                    else {}
                )
            }

            # 先收集原始条目，遍历结束后再按编号合并续表
            raw_tables.append(table)

    # ========================================================
    # Finalize
    # ========================================================

    sections = list(
        section_map.values()
    )

    articles = list(
        article_map.values()
    )

    # --------------------------------------------------------
    # 合并跨页续表：同一编号的多个 table item 合并为一个表格
    # --------------------------------------------------------

    tables = []

    table_by_number = {}

    for table in raw_tables:

        table_number = table.get("table")

        # 无编号表格：直接作为独立表格保留，不参与合并
        if not table_number:

            tables.append(table)

            continue

        if table_number in table_by_number:

            prev = table_by_number[table_number]

            # 续表内容拼接到原表文本之后
            prev["text"] += "\n\n" + table["text"]

            prev["html"] += (
                "\n"
                + (table.get("html") or "")
            )

            prev["page_end"] = table.get("page")

            if table.get("footnote") and not prev.get("footnote"):

                prev["footnote"] = table["footnote"]

        else:

            table_by_number[table_number] = table

            tables.append(table)

    # --------------------------------------------------------
    # 建立 table -> article 关系
    # --------------------------------------------------------

    for table in tables:

        table_id = table["id"]

        table_number = table.get("table")

        if table_number:

            # 优先匹配相同编号条文（表3.1.1 -> 条文3.1.1）
            possible_article_id = (
                f"article_{table_number}"
            )

            if possible_article_id in article_map:

                article_map[
                    possible_article_id
                ]["related_tables"].append(
                    table_id
                )

            else:

                # 如果不存在完全相同编号，
                # 则寻找最近的同 section 条文
                section_prefix = (
                    table_number.rsplit(".", 1)[0]
                    if "." in table_number
                    else table_number
                )

                candidates = []

                for article in article_map.values():

                    article_number = article[
                        "article"
                    ]

                    if article_number.startswith(
                        section_prefix + "."
                    ):

                        candidates.append(
                            article
                        )

                if candidates:

                    candidates[-1][
                        "related_tables"
                    ].append(
                        table_id
                    )

    # --------------------------------------------------------
    # 修复 section：从 article 反推 section
    # --------------------------------------------------------

    for article in articles:

        section_number = (
            article.get("section_number")
        )

        if not section_number:
            continue

        section_id = build_section_id(
            section_number
        )

        if section_id not in section_map:

            section = {

                "id": section_id,

                "standard": STANDARD,

                "edition": EDITION,

                "name": article.get(
                    "section",
                    ""
                ),

                "number": section_number,

                "chapter": article.get(
                    "chapter",
                    ""
                ),

                "page": article.get(
                    "page"
                )
            }

            section_map[
                section_id
            ] = section

    sections = list(
        section_map.values()
    )

    # --------------------------------------------------------
    # 生成 Chunks
    # --------------------------------------------------------

    for article in articles:

        chunk_parts = [

            f"【{DOCUMENT_NAME}】",

            f"【{article['chapter']}】"
            if article["chapter"]
            else "",

            f"【{article['section']}】"
            if article["section"]
            else "",

            f"【条文 {article['article']}】",

            article["text"]
        ]

        related_tables = (
            article.get(
                "related_tables",
                []
            )
        )

        if related_tables:

            table_numbers = []

            for table_id in related_tables:

                for table in tables:

                    if table["id"] == table_id:

                        if table.get("table"):

                            table_numbers.append(
                                table["table"]
                            )

            if table_numbers:

                chunk_parts.append(
                    "【关联表格】"
                    + "、".join(
                        f"表{n}"
                        for n in table_numbers
                    )
                )

        # 条文说明的 chunk 用不同前缀，便于检索时区分
        kind_marker = (
            "【条文说明】"
            if article.get("kind") == "explanation"
            else ""
        )

        if kind_marker:
            chunk_parts.append(kind_marker)

        chunk_text = "\n\n".join(
            p for p in chunk_parts if p
        )

        chunk = {

            "id": f"chunk_{article['id']}",

            "standard": STANDARD,

            "edition": EDITION,

            "chapter": article["chapter"],

            "section": article["section"],

            "article": article["article"],

            "page": article["page"],

            "type": "article",

            "kind": article.get("kind", "text"),

            "source_id": article["id"],

            "text": chunk_text,

            "related_tables": related_tables
        }

        chunks.append(chunk)

    # --------------------------------------------------------
    # Table Chunks
    # --------------------------------------------------------

    for table in tables:

        chunk_parts = [

            f"【{DOCUMENT_NAME}】",

            f"【{table['chapter']}】"
            if table["chapter"]
            else "",

            f"【{table['section']}】"
            if table["section"]
            else "",

            table["text"]
        ]

        chunk_text = "\n\n".join(
            p for p in chunk_parts if p
        )

        chunk = {

            "id": f"chunk_{table['id']}",

            "standard": STANDARD,

            "edition": EDITION,

            "chapter": table["chapter"],

            "section": table["section"],

            "table": table["table"],

            "page": table["page"],

            "type": "table",

            "source_id": table["id"],

            "text": chunk_text,

            "html": table["html"]
        }

        chunks.append(chunk)

    # ========================================================
    # 排序
    # ========================================================

    sections.sort(
        key=lambda x: (
            x.get("page") or 0,
            x.get("number") or ""
        )
    )

    articles.sort(
        key=lambda x: (
            x.get("page") or 0,
            x.get("article") or ""
        )
    )

    tables.sort(
        key=lambda x: (
            x.get("page") or 0,
            x.get("table") or ""
        )
    )

    chunks.sort(
        key=lambda x: (
            x.get("page") or 0,
            x.get("type") or "",
            x.get("article")
            or x.get("table")
            or ""
        )
    )

    # ========================================================
    # Stats
    # ========================================================

    stats = {

        "standard": STANDARD,

        "edition": EDITION,

        "document": DOCUMENT_NAME,

        "source_file": str(
            CONTENT_LIST_PATH
        ),

        "sections": len(sections),

        "articles": len(articles),

        "articles_text": sum(
            1
            for a in articles
            if a.get("kind") == "text"
        ),

        "articles_explanation": sum(
            1
            for a in articles
            if a.get("kind") == "explanation"
        ),

        "tables": len(tables),

        "chunks": len(chunks),

        "article_chunks": sum(
            1
            for c in chunks
            if c["type"] == "article"
        ),

        "table_chunks": sum(
            1
            for c in chunks
            if c["type"] == "table"
        ),

        "articles_with_related_tables": sum(
            1
            for a in articles
            if a.get("related_tables")
        ),

        "tables_with_html": sum(
            1
            for t in tables
            if t.get("html")
        )
    }

    # ========================================================
    # 输出
    # ========================================================

    output_files = {

        "GB50016_sections.json":
            sections,

        "GB50016_articles.json":
            articles,

        "GB50016_tables.json":
            tables,

        "GB50016_chunks.json":
            chunks,

        "GB50016_stats.json":
            stats
    }

    for filename, content in output_files.items():

        output_path = (
            OUTPUT_DIR / filename
        )

        with open(
            output_path,
            "w",
            encoding="utf-8"
        ) as f:

            json.dump(
                content,
                f,
                ensure_ascii=False,
                indent=2
            )

        print(
            f"已生成：{output_path}"
        )

    # ========================================================
    # Console Summary
    # ========================================================

    print()
    print("=" * 70)
    print("构建完成")
    print("=" * 70)

    print(
        f"Sections : {len(sections)}"
    )

    print(
        f"Articles : {len(articles)}"
    )

    print(
        f"  Text        : "
        f"{stats['articles_text']}"
    )

    print(
        f"  Explanation : "
        f"{stats['articles_explanation']}"
    )

    print(
        f"Tables   : {len(tables)}"
    )

    print(
        f"Chunks   : {len(chunks)}"
    )

    print(
        f"  Article chunks : "
        f"{stats['article_chunks']}"
    )

    print(
        f"  Table chunks   : "
        f"{stats['table_chunks']}"
    )

    print(
        f"Articles with related tables : "
        f"{stats['articles_with_related_tables']}"
    )

    print(
        f"Tables with HTML : "
        f"{stats['tables_with_html']}"
    )

    print()

    # ========================================================
    # MVP 验证
    # ========================================================

    print("=" * 70)
    print("MVP 数据检查")
    print("=" * 70)

    if len(sections) < 40:
        print(
            "[WARN] Sections 数量明显偏少，请检查章节识别。"
        )
    else:
        print(
            f"✓ Sections 数量正常（{len(sections)}，"
            f"GB50016 正文小节约 46 个）"
        )

    if len(articles) < 700:
        print(
            "[WARN] Articles 数量明显偏少，请检查条文识别。"
        )
    else:
        print(
            "✓ Articles 数量正常"
        )

    if len(tables) < 100:
        print(
            f"[WARN] Tables = {len(tables)}，"
            f"预期约 110-137（137 为 MinerU item 数，"
            f"跨页续表合并后为逻辑表格数）"
        )
    else:
        print(
            f"✓ Tables = {len(tables)}"
            f"（MinerU item 137，合并续表后 {len(tables)}）"
        )

    if len(chunks) < 850:
        print(
            "[WARN] Chunks 数量偏少"
        )
    else:
        print(
            "✓ Chunks 数量正常"
        )

    print()
    print(
        f"输出目录：{OUTPUT_DIR}"
    )


if __name__ == "__main__":
    main()
