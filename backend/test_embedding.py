from embedding_service import get_embedding


text = "斗拱是中国古代木构建筑中的重要构件。"


embedding = get_embedding(text)


print("向量维度：", len(embedding))

print("前10个向量值：")

print(embedding[:10])