from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()


class QuestionRequest(BaseModel):
    question: str


@app.get("/")
def read_root():
    return {"message": "Architectture Knowledge Agent is running!"}


@app.get("/health")
def health_check():
    return {"status": "ok"}

@app.post("/ask")
def ask_question(request: QuestionRequest):
    return {    
        "question": request.question,
        "answer": "这是一个测试回答。真正的AI回答将在下一步接入。"
    }
    