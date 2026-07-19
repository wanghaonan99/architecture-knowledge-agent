# Architecture Knowledge Agent

建筑专业知识解释器 AI Agent。

一个面向建筑专业学习者、建筑从业者和建筑相关研究人员的 AI 知识问答应用，旨在帮助用户快速获得结构化、易理解的建筑专业知识解释。

---

## 1. 项目简介

在学习和工作过程中，建筑专业人员经常会遇到陌生的建筑术语、建筑构件、建筑技术和相关专业概念。

传统搜索方式通常需要：

```text
提出问题
    ↓
搜索多个网页
    ↓
筛选信息
    ↓
判断信息质量
    ↓
交叉验证
    ↓
整理答案
```

这个过程往往需要较长时间。

Architecture Knowledge Agent 希望通过大语言模型，为用户提供更加高效的建筑专业知识解释。

用户只需要输入一个问题，例如：

> 什么是斗拱？

系统即可返回结构化的建筑专业知识解释。

---

## 2. 产品目标

当前项目的核心目标是：

> 帮助建筑相关用户快速获得专业、清晰、易理解的建筑知识解释。

产品希望逐步实现以下能力：

* Professional：专业
* Understandable：易理解
* Trustworthy：可信
* Traceable：可追溯
* Efficient：高效

当前 MVP 主要验证：

> 用户是否能够通过一个简单的 AI 问答界面，更高效地获取建筑专业知识解释。

---

## 3. 当前 MVP 功能

当前版本为：

**MVP V0.1**

目前已经实现：

* [x] 建筑专业知识问题输入
* [x] React 前端界面
* [x] FastAPI 后端 API
* [x] DeepSeek 大语言模型调用
* [x] Prompt 基础工程
* [x] 前后端 HTTP 通信
* [x] JSON 数据传输
* [x] AI 回答展示
* [x] Markdown 格式回答
* [x] 加载状态
* [x] 基础错误处理
* [x] 空问题检测
* [x] 清空输入和回答
* [x] Git 版本管理

---

## 4. 产品使用流程

```text
用户输入建筑专业问题
        ↓
React 前端
        ↓
HTTP POST 请求
        ↓
FastAPI 后端
        ↓
调用大语言模型 API
        ↓
Prompt 处理
        ↓
DeepSeek 返回回答
        ↓
FastAPI 返回 JSON
        ↓
React 展示回答
```

例如：

```text
用户输入：

什么是斗拱？

        ↓

AI 返回：

斗拱是中国古代木构建筑中的重要构件，
由斗、拱等构件组合而成，
具有承重、传力和出檐等功能。
```

---

## 5. 技术架构

```text
┌──────────────────────────┐
│       用户浏览器          │
│                          │
│      React + Vite         │
│    localhost:5173         │
└────────────┬─────────────┘
             │
             │ HTTP + JSON
             ▼
┌──────────────────────────┐
│       FastAPI 后端        │
│    127.0.0.1:8000         │
│                          │
│       POST /ask           │
└────────────┬─────────────┘
             │
             ▼
┌──────────────────────────┐
│       LLM Service         │
│                          │
│        Prompt             │
│                          │
│      DeepSeek API         │
└──────────────────────────┘
```

---

## 6. 技术栈

### Frontend

* React
* Vite
* JavaScript
* React Markdown

### Backend

* Python
* FastAPI
* Uvicorn
* Pydantic

### AI

* Large Language Model
* DeepSeek API
* Prompt Engineering

### Development

* Git
* Git Bash
* VS Code
* Python Virtual Environment

---

## 7. 项目结构

```text
architecture-knowledge-agent/
│
├── .gitignore
├── README.md
│
├── backend/
│   ├── main.py
│   ├── llm_service.py
│   ├── prompts.py
│   ├── requirements.txt
│   ├── .env
│   └── ...
│
├── frontend/
│   ├── public/
│   ├── src/
│   │   ├── App.jsx
│   │   ├── App.css
│   │   ├── main.jsx
│   │   └── ...
│   │
│   ├── package.json
│   ├── package-lock.json
│   └── vite.config.js
│
└── .git/
```

---

## 8. 后端 API

### Health Check

```http
GET /health
```

返回：

```json
{
  "status": "ok"
}
```

---

### Ask Question

```http
POST /ask
```

请求：

```json
{
  "question": "什么是斗拱？"
}
```

返回：

```json
{
  "question": "什么是斗拱？",
  "answer": "斗拱是中国古代木构建筑中的重要构件..."
}
```

---

## 9. 本地运行

### 9.1 启动后端

进入项目后端目录：

```bash
cd backend
```

激活 Python 虚拟环境：

```bash
..\.venv\Scripts\activate
```

启动 FastAPI：

```bash
uvicorn main:app --reload
```

后端地址：

```text
http://127.0.0.1:8000
```

API 文档：

```text
http://127.0.0.1:8000/docs
```

---

### 9.2 启动前端

打开另一个终端。

进入前端目录：

```bash
cd frontend
```

安装依赖：

```bash
npm install
```

启动开发服务器：

```bash
npm run dev
```

前端地址：

```text
http://localhost:5173
```

---

## 10. 环境变量与 API Key

API Key 不应该直接写入代码。

当前使用环境变量保存 API Key。

例如：

```text
backend/.env
```

内容类似：

```env
DEEPSEEK_API_KEY=your_api_key
```

`.env` 文件不应该提交到 Git。

项目通过 `.gitignore` 忽略：

```text
.env
__pycache__/
*.pyc
node_modules/
```

---

## 11. Prompt 设计原则

当前 Prompt 主要要求模型：

### 专业

使用准确的建筑专业概念。

### 易理解

避免单纯堆砌专业术语。

### 谨慎

对于具体历史数据、尺寸、数量和技术参数，避免随意编造。

### 明确不确定性

如果无法确认某个具体信息，应说明不确定性，而不是虚构来源。

### 专业边界

对于完全不属于建筑领域的问题，可以进行基本解释，但应说明该问题不属于系统的主要专业范围。

---

## 12. 当前版本的局限

当前 MVP 仍然存在一些局限。

### 1. 缺少专业知识库

当前主要依赖大语言模型本身的知识。

因此，系统还没有实现：

```text
建筑规范
    ↓
专业教材
    ↓
学术论文
    ↓
建筑档案
    ↓
专业知识库
```

---

### 2. 暂时没有来源引用

当前回答还不能稳定提供：

* 资料名称
* 原文片段
* 论文来源
* 规范条文
* 页面或章节信息

因此，目前还没有完全实现：

> 可追溯的专业知识回答。

---

### 3. 暂时没有 RAG

当前系统：

```text
用户问题
    ↓
大语言模型
    ↓
AI回答
```

未来计划升级为：

```text
用户问题
    ↓
检索专业知识
    ↓
获取相关资料
    ↓
交给大语言模型
    ↓
基于资料生成回答
    ↓
展示来源
```

---

## 13. 后续开发路线

### V0.1：基础 MVP

```text
文字输入
    ↓
LLM
    ↓
结构化建筑知识解释
```

当前已完成。

---

### V0.2：联网搜索与来源引用

计划增加：

```text
用户问题
    ↓
搜索相关资料
    ↓
筛选资料
    ↓
LLM总结
    ↓
返回回答和来源
```

目标：

* 获取实时信息
* 显示参考来源
* 提高答案可验证性

---

### V0.3：RAG 专业知识库

计划导入：

* 建筑规范
* 建筑教材
* 学术论文
* 古建筑相关资料
* 建筑技术资料

系统架构：

```text
专业资料
    ↓
文本切分
    ↓
Embedding
    ↓
向量数据库
    ↓
相似度检索
    ↓
LLM
    ↓
带来源的专业回答
```

---

### V0.4：多模态输入

计划支持：

* 图片上传
* 建筑构件识别
* OCR
* 摄像头输入

例如：

```text
拍摄建筑构件
        ↓
视觉模型
        ↓
识别建筑对象
        ↓
检索专业知识
        ↓
生成解释
```

---

### V0.5：专业 Agent 工作流

未来可能进一步实现：

```text
用户问题
    ↓
问题分类
    ↓
检索相关资料
    ↓
判断资料可信度
    ↓
生成专业解释
    ↓
检查回答
    ↓
输出答案和来源
```

---

## 14. 项目学习目标

本项目采用：

> AI 辅助开发 + 项目驱动学习

的方式进行开发。

项目过程中重点学习：

* Python 基础
* HTTP 通信
* JSON 数据格式
* REST API
* FastAPI
* React
* 前后端分离
* LLM API 调用
* Prompt Engineering
* Git 版本管理
* RAG
* Agent 工作流
* AI 应用工程化

项目的核心学习方法是：

```text
产品需求
    ↓
确定技术问题
    ↓
学习相关知识
    ↓
AI辅助开发
    ↓
运行代码
    ↓
遇到问题
    ↓
分析错误
    ↓
解决问题
    ↓
理解原理
```

---

## 15. 当前项目状态

```text
产品定位              ✅
问题定义              ✅
MVP 设计              ✅
Python 环境           ✅
FastAPI 后端          ✅
LLM API 调用          ✅
Prompt Engineering    ✅
React 前端            ✅
HTTP 通信             ✅
前后端联调             ✅
基础错误处理           ✅
Git 版本管理           ✅
MVP V0.1               ✅

联网搜索               ⏳
来源引用               ⏳
RAG                    ⏳
专业知识库             ⏳
图片识别               ⏳
OCR                    ⏳
Agent 工作流           ⏳
部署                   ⏳
```

---

## 16. 项目愿景

Architecture Knowledge Agent 的长期目标不是简单地成为一个建筑领域聊天机器人。

更希望逐步构建：

> 一个面向建筑专业知识的智能解释、检索与辅助研究系统。

未来可以服务于：

* 建筑学学习
* 建筑设计
* 古建筑保护
* 建筑历史研究
* 建筑技术研究
* 建筑环境研究
* 建筑规范查询

项目将逐步从：

```text
LLM 问答
    ↓
联网搜索
    ↓
RAG 知识库
    ↓
多模态理解
    ↓
专业 Agent 工作流
```

持续演进。
