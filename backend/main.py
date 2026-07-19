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

    if not request.question.strip():
        return {
            "question": request.question,
            "answer": "请输入一个建筑专业问题。"
        }

    context = retrieve_knowledge(request.question)
    if not context:
        return {
        "question": request.question,
        "answer": "当前知识库中暂未找到与该问题直接相关的资料。"
    }

    answer = ask_deepseek(
        request.question,
        context
    )

    return {
        "question": request.question,
        "answer": answer
    }