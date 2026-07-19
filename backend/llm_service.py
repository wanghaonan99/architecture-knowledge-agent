import os

from dotenv import load_dotenv
from openai import OpenAI

from prompts import SYSTEM_PROMPT

load_dotenv()

client = OpenAI(
    api_key=os.getenv("DEEPSEEK_API_KEY"),
    base_url="https://api.deepseek.com"
)


def ask_deepseek(
    question: str,
    context: str = ""
) -> str:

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

请根据以上参考资料回答用户问题。

回答要求：

1. 优先使用参考资料中的信息。
2. 不要简单复制参考资料，应进行整理和解释。
3. 如果参考资料不足以回答问题，请明确说明。
4. 不要编造参考资料中不存在的具体事实。
5. 回答应清晰、专业、易于理解。
"""
                }

            ],

            stream=False

        )

        return response.choices[0].message.content

    except Exception as e:

        print(
            f"LLM API 调用失败: {e}"
        )

        return (
            "抱歉，AI服务器暂不可用，"
            "请稍后再试。"
        )