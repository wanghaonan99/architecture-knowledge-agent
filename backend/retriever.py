from pathlib import Path


KNOWLEDGE_DIR = Path(__file__).parent / "knowledge"


def retrieve_knowledge(question: str) -> str:
    """
    根据用户问题，从本地知识库中检索相关内容。
    """

    knowledge_text = ""

    for file_path in KNOWLEDGE_DIR.glob("*.txt"):
        content = file_path.read_text(encoding="utf-8")

        if any(keyword in question for keyword in ["斗拱", "斗栱"]):
            knowledge_text += content + "\n"

    return knowledge_text