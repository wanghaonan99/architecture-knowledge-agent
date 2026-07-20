from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from llm_service import ask_deepseek
from retriever import retrieve_knowledge


app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "https://architecture-knowledge-agent.vercel.app"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class QuestionRequest(BaseModel):
    question: str


@app.get("/")
def read_root():
    return {
        "message": "Architecture Knowledge Agent is running!"
    }


@app.get("/health")
def health_check():
    return {
        "status": "ok"
    }


@app.post("/ask")
def ask_question(request: QuestionRequest):

    # 1. 检查问题是否为空
    if not request.question.strip():
        return {
            "question": request.question,
            "answer": "请输入一个建筑专业问题。",
            "sources": []
        }

    # 2. 从知识库检索相关知识
    context = retrieve_knowledge(
        request.question
    )

    # 3. 如果没有找到相关知识
    if not context:

        return {
            "question": request.question,
            "answer": "当前知识库中暂未找到与该问题直接相关的资料。",
            "sources": []
        }

    # 4. 将问题和检索到的知识交给 DeepSeek
    answer = ask_deepseek(
        request.question,
        context
    )

    # 5. 返回最终结果
    return {
        "question": request.question,
        "answer": answer,
        "context": context
    }