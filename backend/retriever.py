from pathlib import Path
import math

from embedding_service import get_embedding


KNOWLEDGE_DIR = Path(__file__).parent / "knowledge"


KNOWLEDGE_INDEX = {
    "斗拱": ["dougong.txt"],
    "斗栱": ["dougong.txt"],
    "营造法式": ["yingzaofashi.txt"],
}


def load_document(file_name: str) -> str:

    file_path = KNOWLEDGE_DIR / file_name

    if not file_path.exists():

        return ""

    return file_path.read_text(
        encoding="utf-8"
    )


def split_into_chunks(
    text: str
) -> list[str]:

    chunks = text.split("\n\n")

    cleaned_chunks = []

    for chunk in chunks:

        chunk = chunk.strip()

        if chunk:

            cleaned_chunks.append(
                chunk
            )

    return cleaned_chunks


def cosine_similarity(
    vector_a: list[float],
    vector_b: list[float]
) -> float:

    dot_product = sum(

        a * b

        for a, b
        in zip(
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


def retrieve_knowledge(
    question: str,
    top_k: int = 3,
    similarity_threshold: float = 0.65
) -> str:

    """
    使用 Embedding 进行语义检索。
    """

    all_chunks = []

    for file_name in set(

        file_name

        for file_names
        in KNOWLEDGE_INDEX.values()

        for file_name
        in file_names

    ):

        document = load_document(
            file_name
        )

        chunks = split_into_chunks(
            document
        )

        all_chunks.extend(
            chunks
        )

    if not all_chunks:

        return ""

    question_embedding = get_embedding(
        question
    )

    scored_chunks = []

    for chunk in all_chunks:

        chunk_embedding = get_embedding(
            chunk
        )

        similarity = cosine_similarity(

            question_embedding,

            chunk_embedding

        )

        scored_chunks.append(

            (

                similarity,

                chunk

            )

        )

    scored_chunks.sort(

        reverse=True

    )

    top_chunks = [

    (

        similarity,

        chunk

    )

    for similarity, chunk
    in scored_chunks[
        :top_k
    ]

    if similarity >= similarity_threshold

]

    return "\n\n".join(

        chunk

        for similarity, chunk
        in top_chunks

    )