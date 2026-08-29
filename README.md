# GB50016 Architecture RAG MVP

面向 `GB 50016-2014《建筑设计防火规范》（2018年版）` 的建筑规范知识 RAG 系统。

当前目标很明确：把规范做成可验证、可检索、可引用的知识库，能够准确找到条文、准确找到表格，并基于知识库给出带条文号和表格编号的回答。系统已跑通完整链路（数据构建 → 向量索引 → 检索 → LLM 回答 → 前端展示），并预留了多规范扩展能力。

## 当前定位

这个项目原本是一个通用建筑知识解释器，现在已经收敛为建筑规范 RAG 实验项目。当前阶段只处理 GB50016，不扩展复杂架构。

暂时不做：

- Ontology
- Knowledge Graph
- Agent 工作流
- 多路 Router
- 复杂 Hybrid Search
- 复杂 Query Rewrite
- 复杂 Reranker

当前优先级：

```text
MinerU 解析结果
  ↓
规范结构化数据集
  ↓
条文 / 表格 Chunk
  ↓
Embedding
  ↓
Retriever
  ↓
DeepSeek 回答
  ↓
测试集评估
```

## MVP 验收标准

第一版 MVP 需要满足：

- 能检索到正确条文
- 能检索到正确表格
- 回答中尽量引用具体条文号
- 涉及表格时引用表格编号
- 不确定时明确说明知识库未找到
- 不编造规范参数、距离、面积、耐火等级等数值

目标数据规模（已通过 `build_knowledge_dataset.py` 验证）：

```text
sections ≈ 47          （GB50016 正文小节，MinerU item 中含 137 个表格条目）
articles ≈ 815         （正文 427 + 条文说明 388）
tables = 116           （137 个 MinerU table item 合并跨页续表后为 116 个逻辑表格）
chunks ≈ 931           （815 条文 chunk + 116 表格 chunk）
```

注意：

- 条文分两类：`kind = "text"`（正文条文）与 `kind = "explanation"`（第 173 页起的条文说明，编号与正文重复，回答时应优先引用正文）
- 跨页大表（如"表 3.1.1"在 p26、"续表3.1.1"在 p27）在构建时已按编号合并为单个表格知识单元
- 已知数据源限制：OCR 偶有缺条（如正文无 4.1.3），表格单元格内嵌公式会残留 LaTeX 转义（如 `$2 8 ^ { \circ }$`），后续可清洗

## 核心数据源

原始规范 PDF：

```text
mineru_test/GB50016.pdf
```

当前确认可用的 MinerU 完整输出：

```text
mineru_test/output_full/GB50016/auto/GB50016_content_list_v2.json
```

这个 JSON 的真实结构是：

```text
顶层 list：466 页
每一页 list：页面内的 paragraph / title / table 等 item
```

已确认 MinerU 识别统计：

```text
paragraph: 2692
title: 204
table: 137
page_number: 456
index: 15
image: 14
equation_interline: 12
page_header: 5
page_footer: 1
list: 1
chart: 1
```

注意：`mineru_test/output_pipeline` 里的同名 JSON 不是主数据源，大小很小，不用于正式构建。

## 项目结构

```text
architecture-knowledge-agent-RAG/
├── README.md
├── .gitignore
├── backend/
│   ├── main.py                      # FastAPI 入口（/ask /models /standards /images）
│   ├── llm_service.py               # DeepSeek 问答（支持动态 key/模型）
│   ├── prompts.py                   # LLM 系统提示词
│   ├── retriever.py                 # 向量检索（Top-K + 阈值策略）
│   ├── embedding_service.py         # 智谱 Embedding（支持动态 key/模型/维度）
│   ├── build_knowledge_dataset.py   # MinerU JSON -> 结构化数据集
│   ├── build_image_links.py         # 图片关联（技术图/表格图）
│   ├── build_embeddings.py          # 向量索引构建（增量缓存、多模型）
│   ├── evaluate.py                  # 评估脚本
│   ├── verify_dataset.py            # 数据集质量验证工具
│   ├── requirements.txt
│   ├── evaluation/                  # 评估集（questions 入库，result 为生成物）
│   │   └── GB50016_eval_questions.json
│   └── .env                         # API Key（不入库）
├── frontend/
│   ├── src/
│   │   ├── App.jsx                  # 主页面（设置面板/配图/动态规范列表）
│   │   └── App.css
│   ├── package.json
│   ├── package-lock.json
│   └── vite.config.js
└── mineru_test/                     # 数据源（107MB，不入库，见"接入新规范"）
    ├── GB50016.pdf
    └── output_full/
        └── GB50016/auto/GB50016_content_list_v2.json
```

数据源与生成物（不入库，可重新生成）：

```text
mineru_test/                        # MinerU 解析输出（含 PDF，约 107MB）
backend/embeddings/embedding_cache.json  # 向量缓存（可重建）
backend/evaluation/result.json      # 评估结果（evaluate.py 生成）
backend/knowledge/regulations/      # 规范 PDF 副本
```

已入库的部署必需数据（clone 后开箱即用）：

```text
backend/knowledge_dataset/          # 结构化数据集（2.5MB）
backend/embeddings/GB50016_embeddings.json  # 默认 512 维向量索引（7.2MB）
backend/static_images/              # 配图 122 张（8.8MB，/images 静态路由优先读取）
```

其中 `backend/knowledge_dataset/` 的结构为：

```text
backend/knowledge_dataset/
├── GB50016_sections.json
├── GB50016_articles.json
├── GB50016_tables.json
├── GB50016_chunks.json
├── GB50016_images.json     ← 运行 build_image_links.py 后生成
└── GB50016_stats.json
```

图片关联（`backend/build_image_links.py`）：

- **技术图（15 张）**：MinerU 的 image/chart item 均带 `image_source.path` 和 `image_caption`。这些图全部位于条文说明部分（p227+），图注编号"图1"~"图13"。通过条文说明文本中的「图N」引用做一对一匹配（如 3.4.7 条文说明引用"图3 山形厂房"），关联到条文说明及同编号正文条文
- **表格图（116 个表格全部）**：MinerU 将每个表格导出为图片，`table item` 的 `image_source` 字段直接指向图片文件，已挂到合并后的逻辑表格
- 关联结果写入 `GB50016_images.json`，并在 `articles.json`/`tables.json`/`chunks.json` 中增加 `related_images`（article chunk）与 `image`（table chunk）字段——检索到条文/表格时可直接展示配图

运行 Embedding 构建脚本后，会生成对应的向量索引文件：

```text
backend/embeddings/
├── embedding_cache.json        （全局向量缓存：{模型:维度:sha256(文本): 向量}，跨规范共享）
└── GB50016_embeddings.json     （931 条，512 维，约 7 MB；其他模型见下）
```

`build_embeddings.py` 支持**增量构建**与**多模型**：

- 直接读取 `knowledge_dataset/{规范}_chunks.json`（如 `GB50016_chunks.json`），按 16 条/批调用智谱 `embedding-3`（512 维）批量接口，每条记录保留 chunk 元数据（chunk_id / type / kind / chapter / section / article / table / page / text / related_images / image）
- **文本 hash 缓存**：缓存 key 为 `模型:维度:sha256(文本)`，命中直接复用（0 API 调用）；仅新增/变更文本才调用 embedding 接口；不同模型/维度互不干扰（旧版无前缀缓存自动迁移为 `embedding-3:512`）
- 索引文件按模型/维度命名：默认 `GB50016_embeddings.json`，其他如 `GB50016_embeddings_embedding3_768.json`
- 用法：
  ```powershell
  python build_embeddings.py                          # 默认（GB50016, embedding-3, 512）
  python build_embeddings.py GB50067                  # 其他规范
  python build_embeddings.py GB50016 embedding-3 768  # 指定模型/维度
  ```

## 后端

后端使用 FastAPI。

核心入口：

```text
backend/main.py
```

主要接口：

```http
GET  /health        # 健康检查
GET  /models        # 可用模型列表（前端设置面板）
GET  /standards     # 已收录规范列表（前端副标题动态显示）
GET  /images/{file} # 规范配图静态资源
POST /ask           # 问答（请求体可携带模型配置）
```

`POST /ask` 流程：

```text
用户问题（+ 可选模型配置）
  ↓
ensure_index()                    # main.py：确认所选 embedding 模型索引可用，缺失则懒构建
  ↓
retrieve_knowledge()              # retriever.py：向量检索 Top-K
  ↓
组织知识库上下文                   # context + sources（含配图信息）
  ↓
ask_deepseek()                    # llm_service.py：DeepSeek 回答（可指定模型/Key）
  ↓
返回 answer + sources
```

## 检索器

核心脚本：

```text
backend/retriever.py
```

- 读取 `embeddings/GB*_embeddings.json`（自动合并所有规范索引，支持后续多规范）
- 流程：问题 Embedding → 余弦相似度 → 排序 → 同编号去重 → Top-K 过滤
- 检索参数（默认值）：`top_k=7`、`similarity_threshold=0.65`
- 排序策略：条文说明降权 0.02（正文优先）、表格微加权 0.015（数值类查询）、同编号正文/说明去重
- 阈值策略：术语定义类问题（"什么是/是什么/如何定义…"）用 0.60——定义类短文本相似度天然偏低（实测正例 0.63~0.72）；其余问题用 0.65（实测无关问题 <0.63，可干净分隔）
- 返回 `context`（喂给 LLM 的知识片段，含条文号/表格号/页码/配图标注）与 `sources`（结构化来源，含 `clause_no`/`table_no`/`images`/`image` 供前端展示配图）

## 数据集构建

核心脚本：

```text
backend/build_knowledge_dataset.py
```

它应该读取：

```text
mineru_test/output_full/GB50016/auto/GB50016_content_list_v2.json
```

并生成：

```text
backend/knowledge_dataset/
├── GB50016_sections.json
├── GB50016_articles.json
├── GB50016_tables.json
├── GB50016_chunks.json
└── GB50016_stats.json
```

Chunk 策略：

- 普通条文：一个条文一个 Chunk
- 超长条文：必要时二次切分
- 普通表格：一个表格一个 Chunk
- 超长表格：必要时拆分
- 每个 Chunk 保留规范名、版本、章节、小节、条文号或表格号、页码
- 条文和表格分别作为知识单元，但保留关联关系

条文 Chunk 示例：

```text
【建筑设计防火规范 GB 50016-2014（2018年版）】

【第3章 厂房和仓库】

【3.1 火灾危险性分类】

【条文 3.1.1】

生产的火灾危险性应根据生产中使用或产生的物质性质及其数量等因素划分，可分为甲、乙、丙、丁、戊类，并应符合表3.1.1的规定。

【关联表格】
表3.1.1 生产的火灾危险性分类
```

表格 Chunk 需要把 MinerU 的 HTML 表格转换为适合 Embedding 的文本，同时保留原始 HTML。

## Embedding 服务

当前 Embedding 服务：

```text
backend/embedding_service.py
```

使用智谱 AI：

```text
model: embedding-3（支持 512/768/1024 维；另有 embedding-2 可选）
dimensions: 512（默认）
```

支持动态参数（API key / 模型 / 维度），供前端设置面板传入；留空使用 `.env` 默认。

## LLM

当前 LLM 服务：

```text
backend/llm_service.py
```

使用 DeepSeek API。回答必须严格依据检索到的知识片段，不得虚构规范条文、页码、数值或来源。

环境变量：

```env
DEEPSEEK_API_KEY=your_deepseek_api_key
ZHIPUAI_API_KEY=your_zhipuai_api_key
```

`.env` 文件不提交到 Git。

## 前端

前端使用 React + Vite。

核心入口：

```text
frontend/src/App.jsx
```

当前页面提供：

- 问题输入（6 个示例问题，两行展示）
- AI 回答展示（Markdown 渲染）
- 来源列表展示（条文号 / 表格号 / 章节 / 页码 / 相关度）
- **配图展示**：条文相关图（图3 山形厂房等）与表格图直接以 `<img>` 渲染（后端 `/images` 静态路由）
- **模型设置面板**（右上角"模型设置"）：输入 Embedding API Key（智谱）与问答 API Key（DeepSeek），选择 embedding 模型/维度（embedding-3 512/768/1024、embedding-2 1024）与问答模型（deepseek-v4-flash / deepseek-chat / deepseek-reasoner）
- **副标题动态显示已收录规范**（`GET /standards` 接口读取 `knowledge_dataset/*_stats.json`），新增规范后前端自动展示，无需改代码

模型与 Key 传递机制：

- 前端把配置放在 `/ask` 请求体中，后端按请求动态创建客户端；留空则使用后端 `.env` 默认
- 切换 embedding 模型/维度后，后端自动为该配置**懒构建索引**（`ensure_index`），首次提问会自动生成对应索引文件（如 `GB50016_embeddings_embedding3_768.json`），后续提问直接复用
- 向量缓存按 `模型:维度:文本hash` 存储，不同模型互不干扰
- 后端地址默认 `http://127.0.0.1:8000`，可用 `VITE_API_BASE` 环境变量覆盖

如果本地调试，需要确认前端请求地址指向本地后端或当前部署后端。

## 本地运行

安装后端依赖：

```powershell
cd backend
python -m pip install -r requirements.txt
```

启动后端：

```powershell
cd backend
uvicorn main:app --reload
```

后端地址：

```text
http://127.0.0.1:8000
```

安装前端依赖：

```powershell
cd frontend
npm install
```

启动前端：

```powershell
cd frontend
npm run dev
```

前端地址：

```text
http://localhost:5173
```

## 接入新规范

以接入 `GB50067《汽车库、修车库、停车场设计防火规范》` 为例，完整流程：

```powershell
# 1. 用 MinerU 解析规范 PDF，得到 content_list JSON
#    输出目录约定：mineru_test/output_full/GB50067/auto/GB50067_content_list_v2.json

# 2. 构建结构化数据集（读取上述 JSON，生成 knowledge_dataset/GB50067_*.json）
cd backend
python build_knowledge_dataset.py   # 需按规范调整 STANDARD / 数据源路径（脚本顶部配置）

# 3. 图片关联（若该规范有技术图/表格图）
python build_image_links.py

# 4. 构建向量索引（增量缓存，只嵌入新文本）
python build_embeddings.py GB50067
```

完成后：

- `GET /standards` 自动返回新规范，前端副标题自动展示
- `retriever.py` 自动合并 `embeddings/GB*_embeddings.json`，问答自动覆盖新规范
- 建议为该规范补充评估集（`evaluation/{规范}_eval_questions.json`，复用 `evaluate.py` 需按文件命名调整）

注意：`build_knowledge_dataset.py` 当前按 GB50016 的文档结构（章节/条文/表格识别规则）编写，接入其他规范时若排版差异较大，需适配其中的标题/条文识别正则。

## 部署

数据（数据集/索引/配图）已随仓库提交，部署环境 clone 后开箱即用，无需在服务器上构建数据。

- **后端**（Render 等）：启动命令 `uvicorn main:app --host 0.0.0.0 --port $PORT`；安装 `requirements.txt`（已精简为运行时依赖，不含 MinerU 的 paddle 等重依赖）
- **环境变量**（部署平台控制台配置，不入 git）：`DEEPSEEK_API_KEY`、`ZHIPUAI_API_KEY`
- **前端**（Vercel 等）：环境变量 `VITE_API_BASE` 指向后端地址（如 `https://xxx.onrender.com`）；`npm run build` 产物为 `frontend/dist`
- 平台开启"监听 GitHub push 自动部署"后，push 即自动更新，无需手动操作
- 配图静态路由 `/images` 读取 `backend/static_images/`（已入库）；如需新增规范配图，将图片放入该目录

## 当前下一步

完整链路已跑通并验证：

```text
结构化数据集（47 sections / 815 articles / 116 tables / 931 chunks）
→ 图片关联（15 技术图 + 116 表格图）
→ 向量索引（931 × 512 维，增量缓存）
→ Retriever（top_k=7、双阈值、同编号去重）
→ 评估集（40/40 PASS）
→ 前端（设置面板 / 配图 / 动态规范列表）
```

后续工作按优先级：

```text
1. 接入第二部规范，验证多规范流程（见"接入新规范"）
2. 扩展评估集（条文说明类、跨章节综合类问题；LLM 回答忠实度人工抽检）
3. 部署（后端 Render/Vercel + 前端 Vercel，需配置 /images 静态目录）
```

## 本次修正的关键点

- MinerU JSON 顶层是 466 个页面列表，遍历需先展开 page 再遍历 item
- 章标题格式为"1 总 则"（数字+空格+名称），非"第X章"
- 小节标题部分为 paragraph 类型（如"4.1 一般规定"），名称首字符需为非数字/字母
- 条文编号兼容 OCR 变体（"2. 1. 23"、"4.2.2甲、乙…"）
- 无编号段落（条文子项）合并进上一条文，保证条文完整
- 条文说明（p173 起）标记 `kind = "explanation"`，与正文区分
- 跨页续表按编号合并，避免重复 chunk id

## 后续评估

评估集已建立并通过（当前 40 题，100% 召回通过）：

```text
backend/evaluation/
├── GB50016_eval_questions.json   （40 个问题：条文 24 / 表格 9 / 配图 4 / 负例 3）
├── result.json                   （最近一次评估结果）
└── 运行：python evaluate.py [Q01 Q29 ...]   # 可指定问题子集
```

评估覆盖：

- 是否召回正确条文（expect_articles 命中 Top-K）
- 是否召回正确表格（expect_tables 命中 Top-K）
- 配图问题是否带出 images
- 负例（知识库外问题）是否正确返回无匹配

当前结果：40/40 PASS（article 24/24、table 9/9、image 4/4、negative 3/3）。

评估驱动的检索参数调优记录：

- `top_k=7`：表 3.4.1 等表格在 rank 7 附近，6 会截断
- 定义类问题阈值 0.60（"什么是裙房？"实测 top1=0.634 高于普通负例上限 0.63，但低于 0.65）
- 负例实测最高 0.628，普通问题阈值 0.65 可隔离

后续扩展方向：条文说明类问题（"为什么…"）、跨章节综合问题、LLM 回答忠实度人工抽检（数值、条文号是否与规范一致）。

这个项目当前追求的是一个能跑通、能验证、能逐步改进的 RAG MVP，而不是一次性做复杂系统。
