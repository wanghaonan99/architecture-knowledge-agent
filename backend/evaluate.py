# -*- coding: utf-8 -*-
"""
RAG 评估脚本：验证检索召回与回答依据。

用法：
    python evaluate.py                # 跑全部问题
    python evaluate.py Q01 Q29        # 只跑指定问题

判定标准（基于 README 验收）：
  - article 类：期望条文号出现在 Top-K -> PASS
  - table 类  ：期望表格号出现在 Top-K -> PASS；仅期望条文命中 -> PARTIAL
  - image 类  ：期望条文命中且 sources 带配图 -> PASS；命中但无图 -> PARTIAL
  - negative  ：无匹配 -> PASS
"""

import json
import sys
from pathlib import Path

from retriever import retrieve_knowledge

BASE_DIR = Path(__file__).resolve().parent

QUESTIONS_FILE = BASE_DIR / "evaluation" / "GB50016_eval_questions.json"

RESULT_FILE = BASE_DIR / "evaluation" / "result.json"

TOP_K = None  # 使用 retriever 默认值（top_k=7）


def evaluate_one(item: dict) -> dict:
    """评估单个问题，返回判定结果。"""

    question = item["question"]

    kwargs = {"question": question}

    if TOP_K:
        kwargs["top_k"] = TOP_K

    result = retrieve_knowledge(**kwargs)

    sources = result.get("sources", [])

    top_clauses = {s.get("clause_no") for s in sources if s.get("clause_no")}
    top_tables = {s.get("table_no") for s in sources if s.get("table_no")}

    expected_articles = set(item.get("expected_articles", []))
    expected_tables = set(item.get("expected_tables", []))

    category = item.get("category", "article")

    article_hit = bool(expected_articles & top_clauses)
    table_hit = bool(expected_tables & top_tables)

    has_image = any(s.get("images") for s in sources)

    if category == "negative":
        status = "PASS" if not sources else "FAIL"
        detail = "无匹配" if not sources else "应无匹配但检索到内容"
    elif category == "table":
        if table_hit:
            status = "PASS"
            detail = "表格命中"
        elif article_hit:
            status = "PARTIAL"
            detail = "仅条文命中，表格未召回"
        else:
            status = "FAIL"
            detail = "条文与表格均未命中"
    elif category == "image":
        if article_hit and has_image:
            status = "PASS"
            detail = "条文命中且带配图"
        elif article_hit:
            status = "PARTIAL"
            detail = "条文命中但未带配图"
        else:
            status = "FAIL"
            detail = "期望条文未命中"
    else:  # article
        if article_hit:
            status = "PASS"
            detail = "条文命中"
        elif table_hit:
            status = "PARTIAL"
            detail = "表格命中但期望条文未命中"
        else:
            status = "FAIL"
            detail = "未命中"

    return {
        "id": item["id"],
        "category": category,
        "question": question,
        "status": status,
        "detail": detail,
        "top_clauses": sorted(top_clauses),
        "top_tables": sorted(top_tables),
        "expected_articles": sorted(expected_articles),
        "expected_tables": sorted(expected_tables),
        "has_image": has_image,
    }


def main():

    questions = json.load(open(QUESTIONS_FILE, encoding="utf-8"))

    only_ids = set(sys.argv[1:])

    if only_ids:
        questions = [q for q in questions if q["id"] in only_ids]

    print("=" * 80)
    print("GB50016 RAG 评估（{} 个问题，Top-K={}）".format(len(questions), TOP_K))
    print("=" * 80)

    results = []

    for item in questions:

        try:

            result = evaluate_one(item)

        except Exception as exc:  # noqa: BLE001

            print("[ERROR] {}: {}".format(item["id"], exc))

            result = {
                "id": item["id"],
                "category": item.get("category"),
                "question": item.get("question"),
                "status": "ERROR",
                "detail": str(exc),
                "top_clauses": [],
                "top_tables": [],
                "expected_articles": item.get("expected_articles", []),
                "expected_tables": item.get("expected_tables", []),
                "has_image": False,
            }

        results.append(result)

        status_mark = {
            "PASS": "✅",
            "PARTIAL": "⚠️",
            "FAIL": "❌",
            "ERROR": "💥",
        }.get(result["status"], "?")

        print(
            "{} {} [{}] {}".format(
                status_mark,
                result["id"],
                result["category"],
                result["question"],
            )
        )
        print(
            "    期望条文:{} 期望表格:{} | 命中条文:{} 命中表格:{} | {}".format(
                result["expected_articles"],
                result["expected_tables"],
                result["top_clauses"][:5],
                result["top_tables"][:5],
                result["detail"],
            )
        )

    # --------------------------------------------------------
    # 汇总
    # --------------------------------------------------------

    print()
    print("=" * 80)
    print("汇总")
    print("=" * 80)

    from collections import Counter

    status_counter = Counter(r["status"] for r in results)
    total = len(results)

    print("PASS: {} / {} ({:.0f}%)".format(
        status_counter["PASS"], total, 100 * status_counter["PASS"] / total))
    print("PARTIAL: {}".format(status_counter["PARTIAL"]))
    print("FAIL: {}".format(status_counter["FAIL"]))

    # 按类别统计
    for category in ["article", "table", "image", "negative"]:

        items = [r for r in results if r["category"] == category]

        if not items:
            continue

        passes = sum(1 for r in items if r["status"] == "PASS")
        partials = sum(1 for r in items if r["status"] == "PARTIAL")

        print("  [{}] {}/{} PASS（{} PARTIAL）".format(
            category, passes, len(items), partials))

    # 输出细节
    with open(RESULT_FILE, "w", encoding="utf-8") as f:

        json.dump(results, f, ensure_ascii=False, indent=2)

    print()
    print("结果已保存：{}".format(RESULT_FILE))


if __name__ == "__main__":
    main()
