from pathlib import Path
import json
import math

from embedding_service import get_embedding


EMBEDDINGS_FILE = (
    Path(__file__).parent
    / "embeddings"
    / "knowledge_embeddings.json"
)


def cosine_similarity(
    vector_a: list[float],
    vector_b: list[float]
) -> float:

    dot_product = sum(

        a * b

        for a, b in zip(
            vector_a,
            vector_b
        )

    )

    norm_a = math.sqrt(

        sum(
            a * a
            for a in vector_a
        )

    )

    norm_b = math.sqrt(

        sum(
            b * b
            for b in vector_b
        )

    )

    if norm_a == 0 or norm_b == 0:

        return 0.0

    return dot_product / (

        norm_a * norm_b

    )


def load_embeddings():

    if not EMBEDDINGS_FILE.exists():

        return []

    with open(

        EMBEDDINGS_FILE,

        "r",

        encoding="utf-8"

    ) as file:

        return json.load(file)


def retrieve_knowledge(

    question: str,

    top_k: int = 3,

    similarity_threshold: float = 0.65

) -> str:

    knowledge_items = load_embeddings()

    if not knowledge_items:

        return ""

    question_embedding = get_embedding(
        question
    )

    scored_chunks = []

    for item in knowledge_items:

        similarity = cosine_similarity(

            question_embedding,

            item["embedding"]

        )

        scored_chunks.append({

            "similarity": similarity,

            "text": item["text"],

            "source": item["source"]

        })

    scored_chunks.sort(

        key=lambda item:
        item["similarity"],

        reverse=True

    )

    top_chunks = [

        item

        for item
        in scored_chunks[:top_k]

        if item["similarity"]
        >= similarity_threshold

    ]

    return "\n\n".join(

    f"""【知识片段】
{item["text"]}

【来源】
{item["source"]}

【相关度】
{item["similarity"]:.3f}"""

    for item in top_chunks

)