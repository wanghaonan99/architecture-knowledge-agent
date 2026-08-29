import os

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

# 默认配置（.env 或参数覆盖）
DEFAULT_EMBEDDING_MODEL = "embedding-3"
DEFAULT_EMBEDDING_DIMENSIONS = 512


def _client(api_key: str | None = None) -> OpenAI:
    """创建智谱客户端；api_key 为空时使用 .env 配置。"""
    return OpenAI(
        api_key=api_key or os.getenv("ZHIPUAI_API_KEY"),
        base_url="https://open.bigmodel.cn/api/paas/v4/",
    )


def get_embedding(
    text: str,
    model: str | None = None,
    dimensions: int | None = None,
    api_key: str | None = None,
) -> list[float]:
    """
    将文本转换为向量。

    参数可覆盖默认模型/维度/API key（前端传入时生效）。
    """

    response = _client(api_key).embeddings.create(
        model=model or DEFAULT_EMBEDDING_MODEL,
        input=text,
        dimensions=dimensions or DEFAULT_EMBEDDING_DIMENSIONS,
    )

    return response.data[0].embedding


def get_embeddings_batch(
    texts: list[str],
    model: str | None = None,
    dimensions: int | None = None,
    api_key: str | None = None,
) -> list[list[float]]:
    """
    批量将文本转换为向量（embedding-3 支持批量输入）。

    返回与输入顺序一致的向量列表。
    """

    if not texts:
        return []

    response = _client(api_key).embeddings.create(
        model=model or DEFAULT_EMBEDDING_MODEL,
        input=texts,
        dimensions=dimensions or DEFAULT_EMBEDDING_DIMENSIONS,
    )

    # OpenAI 兼容接口返回顺序与输入一致
    ordered = sorted(response.data, key=lambda d: d.index)

    return [item.embedding for item in ordered]
