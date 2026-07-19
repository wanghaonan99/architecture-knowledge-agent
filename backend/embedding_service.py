import os

from dotenv import load_dotenv
from openai import OpenAI


load_dotenv()


client = OpenAI(
    api_key=os.getenv("ZHIPUAI_API_KEY"),
    base_url="https://open.bigmodel.cn/api/paas/v4/"
)


def get_embedding(text: str) -> list[float]:
    """
    将文本转换为向量。
    """

    response = client.embeddings.create(
        model="embedding-3",
        input=text,
        dimensions=512
    )

    return response.data[0].embedding