import { useState } from "react"
import ReactMarkdown from "react-markdown"
import "./App.css"


function App() {

  const [question, setQuestion] = useState("")

  const [answer, setAnswer] = useState("")

  const [context, setContext] = useState("")

  const [loading, setLoading] = useState(false)


  async function handleAsk() {

    if (!question.trim()) {

      return

    }


    setLoading(true)

    setAnswer("")

    setContext("")


    try {

      const response = await fetch(

        "https://architecture-knowledge-agent.onrender.com/ask",

        {

          method: "POST",

          headers: {

            "Content-Type":
              "application/json"

          },

          body: JSON.stringify({

            question: question

          })

        }

      )


      const data = await response.json()


      setAnswer(data.answer)

      setContext(data.context || "")


    } catch (error) {

      console.error(error)

      setAnswer(
        "无法连接到后端服务器，请确认 FastAPI 正在运行。"
      )

    }


    setLoading(false)

  }


  return (

    <div className="app">

      <header className="header">

        <h1>
          Architecture Knowledge Agent
        </h1>

        <p>
          建筑专业知识解释器
        </p>

      </header>


      <main className="main">

        <section className="search-section">

          <h2>
            你想了解什么建筑知识？
          </h2>


          <div className="input-area">

            <textarea

              value={question}

              onChange={

                (event) =>

                  setQuestion(
                    event.target.value
                  )

              }

              onKeyDown={

                (event) => {

                  if (

                    event.key === "Enter" &&

                    !event.shiftKey

                  ) {

                    event.preventDefault()

                    handleAsk()

                  }

                }

              }

              placeholder="例如：什么是斗拱？"

              rows="4"

            />


            <button

              onClick={handleAsk}

              disabled={loading}

            >

              {loading

                ? "正在思考..."

                : "开始解释"}

            </button>


            <div className="examples">

              <p>
                你也可以试试：
              </p>


              <button

                className="example-button"

                onClick={() =>

                  setQuestion(
                    "什么是斗拱？"
                  )

                }

              >

                什么是斗拱？

              </button>


              <button

                className="example-button"

                onClick={() =>

                  setQuestion(
                    "什么是抬梁式？"
                  )

                }

              >

                什么是抬梁式？

              </button>


              <button

                className="example-button"

                onClick={() =>

                  setQuestion(
                    "什么是四合院？"
                  )

                }

              >

                什么是四合院？

              </button>

            </div>

          </div>

        </section>


        {answer && (

          <section className="answer-section">

            <h2>
              AI 解释
            </h2>


            <div className="answer-card">

              <ReactMarkdown>

                {answer}

              </ReactMarkdown>

            </div>

          </section>

        )}


        {context && (

          <section className="source-section">

            <h2>
              参考资料
            </h2>


            <div className="source-card">

              <pre>

                {context}

              </pre>

            </div>

          </section>

        )}

      </main>

    </div>

  )

}


export default App