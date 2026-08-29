import { useEffect, useState } from "react"
import ReactMarkdown from "react-markdown"
import "./App.css"

// 后端地址：默认本地 FastAPI，可用 VITE_API_BASE 环境变量覆盖
const API_BASE = import.meta.env.VITE_API_BASE || "http://127.0.0.1:8000"

const EMBEDDING_OPTIONS = [
  { model: "embedding-3", dimensions: 512, label: "智谱 embedding-3（512 维，默认）" },
  { model: "embedding-3", dimensions: 768, label: "智谱 embedding-3（768 维）" },
  { model: "embedding-3", dimensions: 1024, label: "智谱 embedding-3（1024 维）" },
  { model: "embedding-2", dimensions: 1024, label: "智谱 embedding-2（1024 维）" },
]

const LLM_OPTIONS = [
  { id: "deepseek-v4-flash", label: "DeepSeek V4 Flash（默认）" },
  { id: "deepseek-chat", label: "DeepSeek Chat" },
  { id: "deepseek-reasoner", label: "DeepSeek Reasoner" },
]

function imageUrl(file) {
  // file 形如 images/xxx.jpg
  return `${API_BASE}/${file}`
}

function App() {
  const [question, setQuestion] = useState("")
  const [answer, setAnswer] = useState("")
  const [sources, setSources] = useState([])
  const [loading, setLoading] = useState(false)

  // 设置面板状态
  const [showSettings, setShowSettings] = useState(false)
  const [embeddingApiKey, setEmbeddingApiKey] = useState("")
  const [llmApiKey, setLlmApiKey] = useState("")
  const [embeddingModel, setEmbeddingModel] = useState("embedding-3")
  const [embeddingDimensions, setEmbeddingDimensions] = useState(512)
  const [llmModel, setLlmModel] = useState("deepseek-v4-flash")

  // 从后端拉取模型列表（后端为准，前端兜底）
  const [serverModels, setServerModels] = useState(null)

  // 已收录规范列表（副标题动态显示）
  const [standards, setStandards] = useState([])

  useEffect(() => {
    fetch(`${API_BASE}/models`)
      .then((res) => res.json())
      .then((data) => setServerModels(data))
      .catch(() => setServerModels(null))

    fetch(`${API_BASE}/standards`)
      .then((res) => res.json())
      .then((data) => {
        if (Array.isArray(data.standards)) {
          setStandards(data.standards)
        }
      })
      .catch(() => setStandards([]))
  }, [])

  const embeddingOptions = serverModels?.embedding?.length
    ? serverModels.embedding.map((m) => ({
        model: m.model,
        dimensions: m.dimensions,
        label: m.label,
      }))
    : EMBEDDING_OPTIONS

  const llmOptions = serverModels?.llm?.length
    ? serverModels.llm.map((m) => ({ id: m.id, label: m.label }))
    : LLM_OPTIONS

  async function handleAsk() {
    if (!question.trim()) {
      return
    }

    setLoading(true)
    setAnswer("")
    setSources([])

    try {
      const response = await fetch(`${API_BASE}/ask`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          question: question,
          embedding_api_key: embeddingApiKey || null,
          embedding_model: embeddingModel,
          embedding_dimensions: embeddingDimensions,
          llm_api_key: llmApiKey || null,
          llm_model: llmModel,
        }),
      })

      const data = await response.json()

      setAnswer(data.answer || "")
      setSources(Array.isArray(data.sources) ? data.sources : [])
    } catch (error) {
      console.error(error)
      setAnswer("无法连接到后端服务器，请确认 FastAPI 服务正在运行（uvicorn main:app --reload）。")
      setSources([])
    }

    setLoading(false)
  }

  return (
    <div className="app">
      <header className="header">
        <div className="header-main">
          <h1>建筑规范知识库</h1>
          <p>
            {standards.length > 0
              ? `已收录：${standards.map((s) => s.document).join("、")}`
              : "建筑防火设计规范知识检索问答（RAG）"}
          </p>
        </div>

        <button
          className="settings-toggle"
          onClick={() => setShowSettings(!showSettings)}
        >
          {showSettings ? "收起设置" : "模型设置"}
        </button>
      </header>

      {showSettings && (
        <section className="settings-panel">
          <h3>模型设置（留空则使用后端 .env 配置）</h3>

          <div className="settings-grid">
            <label>
              Embedding API Key（智谱 ZHIPUAI）
              <input
                type="password"
                value={embeddingApiKey}
                onChange={(e) => setEmbeddingApiKey(e.target.value)}
                placeholder="zhipu api key（用于向量检索与索引构建）"
                autoComplete="off"
              />
            </label>

            <label>
              Embedding 模型
              <select
                value={`${embeddingModel}|${embeddingDimensions}`}
                onChange={(e) => {
                  const [model, dimensions] = e.target.value.split("|")
                  setEmbeddingModel(model)
                  setEmbeddingDimensions(Number(dimensions))
                }}
              >
                {embeddingOptions.map((opt) => (
                  <option
                    key={`${opt.model}|${opt.dimensions}`}
                    value={`${opt.model}|${opt.dimensions}`}
                  >
                    {opt.label}
                  </option>
                ))}
              </select>
            </label>

            <label>
              问答 API Key（DeepSeek）
              <input
                type="password"
                value={llmApiKey}
                onChange={(e) => setLlmApiKey(e.target.value)}
                placeholder="deepseek api key（用于生成回答）"
                autoComplete="off"
              />
            </label>

            <label>
              问答模型
              <select value={llmModel} onChange={(e) => setLlmModel(e.target.value)}>
                {llmOptions.map((opt) => (
                  <option key={opt.id} value={opt.id}>
                    {opt.label}
                  </option>
                ))}
              </select>
            </label>
          </div>

          <p className="settings-hint">
            切换 Embedding 模型/维度后，首次提问会自动为该配置构建索引（需有效 Embedding API Key）。
          </p>
        </section>
      )}

      <main className="main">
        <section className="search-section">
          <h2>你想了解什么建筑防火知识？</h2>

          <div className="input-area">
            <textarea
              value={question}
              onChange={(event) => setQuestion(event.target.value)}
              onKeyDown={(event) => {
                if (event.key === "Enter" && !event.shiftKey) {
                  event.preventDefault()
                  handleAsk()
                }
              }}
              placeholder="例如：甲类厂房的耐火等级有什么要求？"
              rows="4"
            />

            <button onClick={handleAsk} disabled={loading}>
              {loading ? "正在检索并思考..." : "开始查询"}
            </button>

            <div className="examples">
              <p>你也可以试试：</p>

              <button
                className="example-button"
                onClick={() => setQuestion("甲类厂房的耐火等级有什么要求？")}
              >
                甲类厂房耐火等级
              </button>

              <button
                className="example-button"
                onClick={() => setQuestion("厂房之间的防火间距是多少？")}
              >
                厂房防火间距
              </button>

              <button
                className="example-button"
                onClick={() => setQuestion("民用建筑如何分类？")}
              >
                民用建筑分类
              </button>

              <button
                className="example-button"
                onClick={() => setQuestion("什么是裙房？")}
              >
                什么是裙房？
              </button>

              <button
                className="example-button"
                onClick={() => setQuestion("山形厂房相邻两翼之间的防火间距有什么规定？")}
              >
                山形厂房（含配图）
              </button>

              <button
                className="example-button"
                onClick={() => setQuestion("哪些建筑的消防用电应按一级负荷供电？")}
              >
                消防用电负荷
              </button>
            </div>
          </div>
        </section>

        {answer && (
          <section className="answer-section">
            <h2>AI 回答</h2>

            <div className="answer-card">
              <ReactMarkdown>{answer}</ReactMarkdown>
            </div>
          </section>
        )}

        {sources.length > 0 && (
          <section className="source-section">
            <h2>参考来源（{sources.length}）</h2>

            <div className="source-list">
              {sources.map((source, index) => (
                <article className="source-card" key={`${source.clause_no || source.table_no || source.id}-${index}`}>
                  <div className="source-meta">
                    <strong>{source.title || "未知资料"}</strong>
                    <span className="source-kind">
                      {source.type === "table"
                        ? "表格"
                        : source.kind === "explanation"
                          ? "条文说明"
                          : "条文"}
                    </span>
                  </div>

                  <div className="source-tags">
                    {source.chapter && <span>{source.chapter}</span>}
                    {source.section && <span>{source.section}</span>}
                    {source.clause_no && <span>条文 {source.clause_no}</span>}
                    {source.table_no && <span>表 {source.table_no}</span>}
                    {source.page && <span>第 {source.page} 页</span>}
                    {typeof source.score === "number" && (
                      <span>相关度 {source.score}</span>
                    )}
                  </div>

                  {source.snippet && <p className="source-snippet">{source.snippet}</p>}

                  {(source.images?.length > 0 || source.image) && (
                    <div className="source-images">
                      {source.images?.map((img, imgIndex) => (
                        <figure key={`img-${imgIndex}`}>
                          <img
                            src={imageUrl(img.file)}
                            alt={img.caption || img.number || "配图"}
                            loading="lazy"
                          />
                          <figcaption>
                            {img.number || ""} {img.caption || ""}
                          </figcaption>
                        </figure>
                      ))}
                      {source.image && (
                        <figure>
                          <img
                            src={imageUrl(source.image)}
                            alt={`表 ${source.table_no || ""}`}
                            loading="lazy"
                          />
                          <figcaption>表 {source.table_no || ""}（表格图）</figcaption>
                        </figure>
                      )}
                    </div>
                  )}
                </article>
              ))}
            </div>
          </section>
        )}
      </main>
    </div>
  )
}

export default App
