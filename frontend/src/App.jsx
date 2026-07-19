import { useState } from "react";
import ReactMarkdown from "react-markdown";
import "./App.css";

function App() {
  const [question, setQuestion] = useState("");
  const [answer, setAnswer] = useState("");

async function handleSubmit(event) {
  event.preventDefault();

  console.log("开始提交问题：", question);

  if (!question.trim()) {
    setAnswer("请输入一个建筑专业问题。");
    return;
  }

  setAnswer("正在思考中...");

  try {
    const response = await fetch("http://127.0.0.1:8000/ask", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        question: question,
      }),
    });

    const data = await response.json();

    setAnswer(data.answer);
  } catch (error) {
    console.error("请求失败：", error);

    setAnswer("无法连接到 AI 服务，请确认后端服务正在运行。");
  }
}

  return (
    <div className="app">
      <header className="header">
        <h1>Architecture Knowledge Agent</h1>
        <p>建筑专业知识解释器</p>
      </header>

      <main className="main-content">
        <section className="question-section">
          <h2>你想了解什么建筑知识？</h2>

          <form onSubmit={handleSubmit}>
            <textarea
              value={question}
              onChange={(event) => setQuestion(event.target.value)}
              placeholder="例如：什么是斗拱？"
              rows="5"
            />

            <button type="submit">
              开始解释
            </button>
          </form>
        </section>

        {answer && (
          <section className="answer-section">
            <h2>AI回答</h2>

            <div className="answer-content">
              <ReactMarkdown>
                {answer}
              </ReactMarkdown>
            </div>
          </section>
        )}
      </main>
    </div>
  );
}

export default App;