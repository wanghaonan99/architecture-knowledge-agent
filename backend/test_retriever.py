from retriever import retrieve_knowledge


questions = [

    "什么是斗拱？",

    "斗拱有哪些功能？",

    "位于柱头与屋架之间的组合构件是什么？",

    "什么是营造法式？",

    "什么是哥特式建筑？",

]


for question in questions:

    print("=" * 60)

    print(f"问题：{question}")

    context = retrieve_knowledge(

        question,

        top_k=2

    )

    if context:

        print("检索结果：")

        print(context)

    else:

        print("未找到相关知识。")