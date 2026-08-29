import json
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pathlib import Path
from pydantic import BaseModel

import build_embeddings
from llm_service import ask_deepseek
from retriever import retrieve_knowledge

app = FastAPI()

# 规范配图静态目录（sources[].images[].file / [].image 形如 images/xxx.jpg）
# 优先 backend/static_images/（入库，部署环境可用），否则回退本地 mineru_test 输出
STATIC_IMAGES_DIR = (
    Path(__file__).resolve().parent / "static_images"
)

LOCAL_IMAGES_DIR = (
    Path(__file__).resolve().parent.parent
    / "mineru_test" / "output_full" / "GB50016" / "auto" / "images"
)

IMAGES_DIR = (
    STATIC_IMAGES_DIR
    if STATIC_IMAGES_DIR.exists()
    else LOCAL_IMAGES_DIR
)

if IMAGES_DIR.exists():
    app.mount("/images", StaticFiles(directory=str(IMAGES_DIR)), name="images")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "https://architecture-knowledge-agent.vercel.app",
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


class QuestionRequest(BaseModel):
    question: str
    # 模型配置（前端设置面板传入；留空则用后端 .env 默认）
    embedding_api_key: str | None = None
    embedding_model: str = "embedding-3"
    embedding_dimensions: int = 512
    llm_api_key: str | None = None
    llm_model: str = "deepseek-v4-flash"


def ensure_index(model: str, dimensions: int, api_key: str | None) -> str:
    """
    确保所选 embedding 模型/维度有可用索引；缺失时自动构建。
    返回空字符串表示就绪，否则返回错误信息。
    """

    missing = []

    for chunks_path in build_embeddings.KNOWLEDGE_DIR.glob("*_chunks.json"):

        standard = chunks_path.name[: -len("_chunks.json")]

        index_path = (
            build_embeddings.EMBEDDINGS_DIR
            / build_embeddings.index_file_name(standard, model, dimensions)
        )

        if not index_path.exists():

            missing.append(standard)

    if not missing:

        return ""

    try:

        for standard in missing:

            build_embeddings.build_embeddings(
                standard, model, dimensions, api_key,
            )

    except Exception as exc:  # noqa: BLE001

        return f"索引构建失败（{exc}）。请检查 Embedding API Key 与网络。模型 {model}（{dimensions} 维）尚无索引。"

    return ""


@app.get("/")
def read_root():
    return {
        "message": "Architecture Knowledge Agent RAG experiment is running!"
    }


@app.get("/health")
def health_check():
    return {
        "status": "ok"
    }


@app.get("/standards")
def list_standards():
    """当前知识库已收录的规范列表（前端副标题动态显示）。"""
    standards = []

    for stats_path in sorted(build_embeddings.KNOWLEDGE_DIR.glob("*_stats.json")):

        try:

            stats = json.load(open(stats_path, encoding="utf-8"))

            standards.append({
                "standard": stats.get("standard", ""),
                "document": stats.get("document", ""),
                "articles": stats.get("articles"),
                "tables": stats.get("tables"),
            })

        except Exception:  # noqa: BLE001
            continue

    return {"standards": standards}


@app.get("/models")
def list_models():
    """可用模型列表（前端设置面板使用）。"""
    return {
        "embedding": [
            {"model": "embedding-3", "dimensions": 512, "label": "智谱 embedding-3（512 维，默认）"},
            {"model": "embedding-3", "dimensions": 768, "label": "智谱 embedding-3（768 维）"},
            {"model": "embedding-3", "dimensions": 1024, "label": "智谱 embedding-3（1024 维）"},
            {"model": "embedding-2", "dimensions": 1024, "label": "智谱 embedding-2（1024 维）"},
        ],
        "llm": [
            {"id": "deepseek-v4-flash", "label": "DeepSeek V4 Flash（默认）"},
            {"id": "deepseek-chat", "label": "DeepSeek Chat"},
            {"id": "deepseek-reasoner", "label": "DeepSeek Reasoner"},
        ],
    }


@app.post("/ask")
def ask_question(request: QuestionRequest):
    question = request.question.strip()

    if not question:
        return {
            "question": request.question,
            "answer": "请输入一个建筑专业问题。",
            "sources": [],
        }

    # 确保所选 embedding 模型的索引可用
    index_error = ensure_index(
        request.embedding_model,
        request.embedding_dimensions,
        request.embedding_api_key,
    )

    if index_error:
        return {
            "question": request.question,
            "answer": index_error,
            "sources": [],
        }

    retrieval = retrieve_knowledge(
        question,
        embedding_model=request.embedding_model,
        embedding_dimensions=request.embedding_dimensions,
        embedding_api_key=request.embedding_api_key,
    )

    context = retrieval.get("context", "")
    sources = retrieval.get("sources", [])

    if not context:
        return {
            "question": request.question,
            "answer": "当前知识库中暂未检索到与该问题直接相关的可靠资料。",
            "sources": [],
        }

    answer = ask_deepseek(
        question,
        context,
        api_key=request.llm_api_key,
        model=request.llm_model,
    )

    return {
        "question": request.question,
        "answer": answer,
        "sources": sources,
        "context": context,
    }
