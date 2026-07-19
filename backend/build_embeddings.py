import json
from pathlib import Path

from embedding_service import get_embedding
from retriever import (
    KNOWLEDGE_INDEX,
    load_document,
    split_into_chunks
)


EMBEDDINGS_DIR = Path(__file__).parent / "embeddings"

EMBEDDINGS_FILE = (
    EMBEDDINGS_DIR / "knowledge_embeddings.json"
)


def build_embeddings():

    all_chunks = []

    knowledge_files = set(

        file_name

        for file_names
        in KNOWLEDGE_INDEX.values()

        for file_name
        in file_names

    )

    for file_name in knowledge_files:

        document = load_document(
            file_name
        )

        chunks = split_into_chunks(
            document
        )

        for chunk in chunks:

            print(
                f"正在生成向量：{chunk[:30]}..."
            )

            embedding = get_embedding(
                chunk
            )

            all_chunks.append({

                "source": file_name,

                "text": chunk,

                "embedding": embedding

            })

    EMBEDDINGS_DIR.mkdir(
        exist_ok=True
    )

    with open(

        EMBEDDINGS_FILE,

        "w",

        encoding="utf-8"

    ) as file:

        json.dump(

            all_chunks,

            file,

            ensure_ascii=False

        )

    print()

    print(
        f"成功保存 {len(all_chunks)} 个知识片段。"
    )

    print(
        f"文件位置：{EMBEDDINGS_FILE}"
    )


if __name__ == "__main__":

    build_embeddings()