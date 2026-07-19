from embedding_service import get_embedding
from retriever import cosine_similarity


text_a = "斗拱是中国古代木构建筑中的重要构件。"

text_b = "斗拱位于柱头与屋架之间，具有承重和支撑作用。"

text_c = "今天的天气非常晴朗。"


vector_a = get_embedding(text_a)

vector_b = get_embedding(text_b)

vector_c = get_embedding(text_c)


similarity_ab = cosine_similarity(
    vector_a,
    vector_b
)


similarity_ac = cosine_similarity(
    vector_a,
    vector_c
)


print(
    "文本 A 与文本 B 的相似度：",
    similarity_ab
)


print(
    "文本 A 与文本 C 的相似度：",
    similarity_ac
)