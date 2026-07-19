from retriever import retrieve_knowledge


question = "什么是斗拱？"

context = retrieve_knowledge(question)

print("检索结果：")
print("=" * 50)
print(context)