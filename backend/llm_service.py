import os

from dotenv import load_dotenv
from openai import OpenAI

from prompts import SYSTEM_PROMPT

load_dotenv()

client = OpenAI(
    api_key=os.getenv("DEEPSEEK_API_KEY"),
    base_url="https://api.deepseek.com"
)


def ask_deepseek(question: str, context: str) -> str:
    try:
        response = client.chat.completions.create(
            model="deepseek-v4-flash",
            messages=[
                {
                    "role": "system",
                    "content": SYSTEM_PROMPT
                },
{
    "role": "user",
    "content": f"""
【参考资料】
{context}

【用户问题】
{question}
"""
}
            ],
            stream=False
        )

        return response.choices[0].message.content

    except Exception as e:
        print(f"LLM API 调用失败: {e}")

        return "抱歉，AI服务器暂不可用，请稍后再试。"