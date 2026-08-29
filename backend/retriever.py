"""
GB50016 知识检索器。

读取 embeddings/ 下的向量索引（支持多规范：自动合并所有 GB*_embeddings.json），
流程：
    问题 -> Embedding -> 余弦相似度 Top-K -> 格式化 context + sources

sources 附带图片信息（related_images / image），前端可直接展示配图。
"""

import glob
import json
import math
import re
from pathlib import Path
from typing import Any

from embedding_service import get_embedding

BASE_DIR = Path(__file__).resolve().parent

EMBEDDINGS_DIR = BASE_DIR / "embeddings"

DOCUMENT_NAME = "建筑设计防火规范 GB 50016-2014（2018年版）"

# 默认 embedding 配置（与默认索引一致）
DEFAULT_EMBEDDING_MODEL = "embedding-3"
DEFAULT_EMBEDDING_DIMENSIONS = 512


def cosine_similarity(vector_a: list[float], vector_b: list[float]) -> float:
    dot_product = sum(a * b for a, b in zip(vector_a, vector_b))
    norm_a = math.sqrt(sum(a * a for a in vector_a))
    norm_b = math.sqrt(sum(b * b for b in vector_b))

    if norm_a == 0 or norm_b == 0:
        return 0.0

    return dot_product / (norm_a * norm_b)


def _index_file_name(model: str, dimensions: int) -> str:
    """按模型/维度匹配索引文件（与 build_embeddings 的命名一致）。"""
    if model == DEFAULT_EMBEDDING_MODEL and dimensions == DEFAULT_EMBEDDING_DIMENSIONS:
        return "GB*_embeddings.json"
    tag = model.replace("-", "")
    return f"GB*_embeddings_{tag}_{dimensions}.json"


def load_indexes(
    model: str = DEFAULT_EMBEDDING_MODEL,
    dimensions: int = DEFAULT_EMBEDDING_DIMENSIONS,
) -> list[dict[str, Any]]:
    """加载所有规范向量索引（按模型/维度匹配文件）。"""
    records: list[dict[str, Any]] = []

    pattern = _index_file_name(model, dimensions)

    for path in sorted(glob.glob(str(EMBEDDINGS_DIR / pattern))):

        records.extend(json.load(open(path, encoding="utf-8")))

    return records


def make_source(item: dict[str, Any], score: float) -> dict[str, Any]:
    """把索引记录转换为前端/LLM 可用的来源结构。"""

    text = item.get("text", "")

    snippet = text[:220] + ("..." if len(text) > 220 else "")

    kind = item.get("kind")

    return {
        "id": item.get("chunk_id", ""),
        "type": item.get("type", ""),
        "kind": kind,
        "title": DOCUMENT_NAME,
        "chapter": item.get("chapter", ""),
        "section": item.get("section", ""),
        "clause_no": item.get("article") or "",
        "table_no": item.get("table") or "",
        "page": item.get("page") or "",
        "snippet": snippet,
        "score": round(score, 3),
        # 配图：条文图（related_images 从 chunks 匹配）或表格图（image）
        "images": item.get("related_images", []),
        "image": item.get("image", ""),
    }


def format_context(matches: list[dict[str, Any]]) -> str:
    """把 Top-K 匹配格式化为 LLM 上下文。"""

    blocks: list[str] = []

    for index, match in enumerate(matches, start=1):

        item = match["item"]

        source = make_source(item, match["score"])

        label_parts = [DOCUMENT_NAME]

        if source["chapter"]:
            label_parts.append(source["chapter"])

        if source["section"]:
            label_parts.append(source["section"])

        if source["clause_no"]:
            label_parts.append(f"条文 {source['clause_no']}")

        if source["table_no"]:
            label_parts.append(f"表 {source['table_no']}")

        if source["kind"] == "explanation":
            label_parts.append("（条文说明）")

        if source["page"]:
            label_parts.append(f"第 {source['page']} 页")

        image_note = ""

        if source["images"]:

            image_note = "；配图：" + "、".join(
                f"{img.get('number') or '图'} {img.get('caption') or ''}"
                for img in source["images"]
            )

        blocks.append(
            "【知识片段 {}】\n{}\n\n【来源】\n{}【相关度】\n{:.3f}{}".format(
                index,
                item.get("text", ""),
                "，".join(part for part in label_parts if part) + "\n",
                match["score"],
                image_note,
            )
        )

    return "\n\n".join(blocks)


def is_definition_question(question: str) -> bool:
    """判断是否为术语定义类问题（"什么是裙房？"）。"""
    return bool(re.search(r"(什么是|是什么|指什么|如何定义|怎么定义)", question))


def retrieve_knowledge(
    question: str,
    top_k: int = 7,
    similarity_threshold: float = 0.65,
    embedding_model: str = DEFAULT_EMBEDDING_MODEL,
    embedding_dimensions: int = DEFAULT_EMBEDDING_DIMENSIONS,
    embedding_api_key: str | None = None,
) -> dict[str, Any]:
    """检索知识库，返回 context / sources / matches。

    阈值策略：
    - 术语定义类问题（什么是/是什么…）用 0.60——定义类短文本的
      embedding 相似度天然偏低（实测正例 0.63~0.72）
    - 其余问题用 0.65（实测无关问题 <0.63，可干净分隔）
    """

    records = load_indexes(embedding_model, embedding_dimensions)

    if not records:

        return {"context": "", "sources": [], "matches": []}

    if is_definition_question(question):

        similarity_threshold = 0.60

    try:

        question_embedding = get_embedding(
            question,
            model=embedding_model,
            dimensions=embedding_dimensions,
            api_key=embedding_api_key,
        )

    except Exception as exc:  # noqa: BLE001

        print(f"Embedding query failed: {exc}")

        return {"context": "", "sources": [], "matches": []}

    scored: list[dict[str, Any]] = []

    for record in records:

        similarity = cosine_similarity(
            question_embedding,
            record["embedding"],
        )

        # 条文说明降权（正文优先）+ 表格微加权（数值类查询）
        final_score = similarity

        if record.get("kind") == "explanation":
            final_score -= 0.02

        if record.get("type") == "table":
            final_score += 0.015

        scored.append(
            {
                "score": final_score,
                "semantic": similarity,
                "item": record,
            }
        )

    scored.sort(key=lambda item: item["score"], reverse=True)

    # 同编号去重：正文与条文说明（或续表）同编号时保留最高分，
    # 避免说明类 chunk 占满 Top-K 稀释召回
    seen: set[tuple[str, str]] = set()

    unique_matches: list[dict[str, Any]] = []

    for match in scored:

        record = match["item"]

        key = (
            record.get("type", ""),
            record.get("article") or record.get("table") or "",
        )

        if key in seen:
            continue

        seen.add(key)

        unique_matches.append(match)

        if len(unique_matches) >= top_k * 2:
            break

    top_matches = [
        item
        for item in unique_matches[:top_k]
        if item["score"] >= similarity_threshold
    ]

    return {
        "context": format_context(top_matches),
        "sources": [make_source(item["item"], item["score"]) for item in top_matches],
        "matches": top_matches,
    }
