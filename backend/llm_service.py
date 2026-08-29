import os

from dotenv import load_dotenv
from openai import OpenAI

from prompts import SYSTEM_PROMPT

load_dotenv()

# 默认配置（.env 或参数覆盖）
DEFAULT_LLM_MODEL = "deepseek-v4-flash"


def ask_deepseek(
    question: str,
    context: str = "",
    api_key: str | None = None,
    model: str | None = None,
) -> str:
    """调用 DeepSeek 回答；api_key/model 可由前端传入覆盖 .env 默认。"""

    try:

        client = OpenAI(
            api_key=api_key or os.getenv("DEEPSEEK_API_KEY"),
            base_url="https://api.deepseek.com",
        )

        response = client.chat.completions.create(
            model=model or DEFAULT_LLM_MODEL,
            messages=[
                {
                    "role": "system",
                    "content": SYSTEM_PROMPT,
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
4. 不要编造参考资料中不存在的条文、数值、事实或来源。
5. 引用规范内容时必须给出具体的条文号（如 3.1.1）或表格编号（如表 3.1.1），依据来自【来源】标注。
6. 优先引用正文条文；若只能依据标记为（条文说明）的片段，请注明这是条文说明内容。
7. 若参考片段标注了配图，可在回答中提及相关示意图（如"图3 山形厂房"），便于用户查看。
8. 涉及建筑规范时，提醒用户最终应以正式规范文本和专业审查为准。
""",
                },
            ],
            stream=False,
        )

        return response.choices[0].message.content

    except Exception as exc:
        print(f"LLM API 调用失败: {exc}")
        return "抱歉，AI 服务暂时不可用，请稍后再试。"
