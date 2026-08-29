"""
Embedding 构建脚本（支持多模型，增量缓存）。

设计：
- 全局向量缓存 embedding_cache.json：{ "model:dimensions:sha256(文本)": [向量] }
- 同一文本在不同模型/维度下分别缓存，切换模型不重复嵌入已缓存的组合
- 输出索引文件按模型区分：
    GB50016_embeddings.json                  （默认：embedding-3 / 512 维）
    GB50016_embeddings_e3_768.json           （embedding-3 / 768 维）
    GB50016_embeddings_e2_1024.json          （embedding-2 / 1024 维）

用法：
    python build_embeddings.py                       # 默认配置（embedding-3, 512）
    python build_embeddings.py GB50067               # 其他规范
    python build_embeddings.py GB50016 embedding-3 768
"""

import hashlib
import json
import sys
import time
from pathlib import Path

from embedding_service import get_embeddings_batch

BASE_DIR = Path(__file__).resolve().parent

KNOWLEDGE_DIR = BASE_DIR / "knowledge_dataset"

EMBEDDINGS_DIR = BASE_DIR / "embeddings"

# 全局向量缓存（跨规范、跨模型共享）
CACHE_FILE = EMBEDDINGS_DIR / "embedding_cache.json"

# 每批请求的文本数
BATCH_SIZE = 16

# embedding 服务限流等待（秒）
RETRY_SLEEP = 2.0

# 默认配置
DEFAULT_MODEL = "embedding-3"
DEFAULT_DIMENSIONS = 512

# 旧版缓存 key 对应的模型配置（无前缀 key 视为该配置）
LEGACY_MODEL = "embedding-3"
LEGACY_DIMENSIONS = 512


def cache_key(text: str, model: str, dimensions: int) -> str:
    return "{}:{}:{}".format(
        model, dimensions,
        hashlib.sha256(text.encode("utf-8")).hexdigest(),
    )


def index_file_name(standard: str, model: str, dimensions: int) -> str:
    """索引文件名：默认配置保持旧文件名，其他模型带后缀。"""
    if model == DEFAULT_MODEL and dimensions == DEFAULT_DIMENSIONS:
        return f"{standard}_embeddings.json"
    tag = model.replace("-", "")  # embedding-3 -> embedding3
    return f"{standard}_embeddings_{tag}_{dimensions}.json"


def load_cache() -> dict:
    """加载向量缓存；兼容旧版无前缀 key（embedding-3:512）。"""

    cache = {}

    if CACHE_FILE.exists():
        raw = json.load(open(CACHE_FILE, encoding="utf-8"))

        for key, value in raw.items():

            if ":" in key.split(":", 2)[0] or key.count(":") >= 2:
                cache[key] = value
            else:
                # 旧版 key：纯 sha256，视为默认模型
                cache[
                    "{}:{}:{}".format(LEGACY_MODEL, LEGACY_DIMENSIONS, key)
                ] = value

    return cache


def save_cache(cache: dict) -> None:

    EMBEDDINGS_DIR.mkdir(exist_ok=True)

    with open(CACHE_FILE, "w", encoding="utf-8") as f:

        json.dump(cache, f, ensure_ascii=False)


def build_embeddings(
    standard: str = "GB50016",
    model: str = DEFAULT_MODEL,
    dimensions: int = DEFAULT_DIMENSIONS,
    api_key: str | None = None,
) -> str:
    """构建/更新某规范的向量索引，返回索引文件路径。"""

    print("=" * 60)
    print(f"Embedding Builder - {standard} | {model} | {dimensions}d")
    print("=" * 60)

    chunks_path = KNOWLEDGE_DIR / f"{standard}_chunks.json"

    if not chunks_path.exists():

        raise FileNotFoundError(f"找不到 chunk 文件：{chunks_path}")

    chunks = json.load(open(chunks_path, encoding="utf-8"))

    print(f"读取 chunk 数：{len(chunks)}")

    cache = load_cache()

    print(f"缓存条目数：{len(cache)}")

    records = []
    hit_count = 0
    new_items = []

    for chunk in chunks:

        key = cache_key(chunk["text"], model, dimensions)

        embedding = cache.get(key)

        if embedding is not None:

            hit_count += 1

        else:

            new_items.append((chunk, key))

    print(f"缓存命中：{hit_count}，需新嵌入：{len(new_items)}")

    failed = []

    for start in range(0, len(new_items), BATCH_SIZE):

        batch = new_items[start:start + BATCH_SIZE]

        texts = [chunk["text"] for chunk, _ in batch]

        try:

            embeddings = get_embeddings_batch(
                texts, model=model, dimensions=dimensions, api_key=api_key,
            )

        except Exception as exc:  # noqa: BLE001

            print(f"[ERROR] 批次 {start}-{start + len(batch)} 失败：{exc}")

            embeddings = []

            for chunk, key in batch:

                try:

                    vec = get_embeddings_batch(
                        [chunk["text"]],
                        model=model,
                        dimensions=dimensions,
                        api_key=api_key,
                    )[0]

                    cache[key] = vec

                    embeddings.append(vec)

                    time.sleep(RETRY_SLEEP)

                except Exception as inner:  # noqa: BLE001

                    print(f"[ERROR] chunk {chunk['id']} 失败：{inner}")

                    failed.append(chunk["id"])

                    embeddings.append(None)

        for (chunk, key), embedding in zip(batch, embeddings):

            if embedding is None:
                continue

            cache[key] = embedding

        done = start + len(batch)

        print(f"  新嵌入进度 {done}/{len(new_items)}")

        time.sleep(0.5)

    for chunk in chunks:

        key = cache_key(chunk["text"], model, dimensions)

        embedding = cache.get(key)

        if embedding is None:
            continue

        record = {
            "chunk_id": chunk["id"],
            "type": chunk["type"],
            "kind": chunk.get("kind"),
            "chapter": chunk.get("chapter", ""),
            "section": chunk.get("section", ""),
            "article": chunk.get("article"),
            "table": chunk.get("table"),
            "page": chunk.get("page"),
            "text": chunk["text"],
            "related_images": chunk.get("related_images", []),
            "image": chunk.get("image", ""),
            "embedding": embedding,
        }

        records.append(record)

    save_cache(cache)

    output_file = EMBEDDINGS_DIR / index_file_name(standard, model, dimensions)

    with open(output_file, "w", encoding="utf-8") as f:

        json.dump(records, f, ensure_ascii=False)

    print()
    print("=" * 60)
    print("Embedding 构建完成")
    print("=" * 60)

    print(f"索引条目：{len(records)} / {len(chunks)}")
    print(f"缓存命中：{hit_count}，新嵌入：{len(new_items) - len(failed)}")

    if failed:

        print(f"失败：{len(failed)}")
        print("失败 chunk:", failed[:20])

    dims = len(records[0]["embedding"]) if records else 0

    print(f"维度：{dims}")
    print(f"索引输出：{output_file}")

    return str(output_file)


if __name__ == "__main__":

    args = sys.argv[1:]

    standard = args[0] if len(args) > 0 else "GB50016"

    model = args[1] if len(args) > 1 else DEFAULT_MODEL

    dimensions = int(args[2]) if len(args) > 2 else DEFAULT_DIMENSIONS

    build_embeddings(standard, model, dimensions)
