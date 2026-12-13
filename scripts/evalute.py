from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

# Ensure the project root is available when this script is executed directly.
ROOT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT_DIR))

# Ensure relative paths (e.g. vector_store/) resolve from project root.
os.chdir(ROOT_DIR)

from app.rag import RAGService
from app.language import matches_language


QUESTIONS_FILE = ROOT_DIR / "questions.json"
MAX_SOURCES = 5


def extract_required_facts(expected_answer: str) -> list[str]:
    """
    Extract the key numerical facts from the primary expected answer.

    Parenthetical explanations and notes are excluded because they may
    contain additional context that is not essential to the answer.
    """
    primary_answer = expected_answer.split("(", 1)[0]
    primary_answer = primary_answer.split("Note:", 1)[0]

    return re.findall(r"\d+(?::\d+)?(?:\.\d+)?", primary_answer)


def evaluate_question(
    question_data: dict,
    rag: RAGService,
) -> dict:
    question_id = question_data["id"]
    question = question_data["question"]
    expected_answerable = question_data["answerable"]
    expected_answer = question_data["expected_answer"]
    expected_document = question_data["source_document"]
    language = question_data["language"]

    result = rag.answer_question(question)

    answer = result["answer"]
    answerable = result["answerable"]
    sources = result["sources"]

    source_documents = {
        source["document"] for source in sources
    }

    # 1. Check answerability.
    answerability_ok = answerable == expected_answerable

    # 2. Check the key numerical facts in answerable responses.
    required_facts = extract_required_facts(expected_answer)

    if expected_answerable:
        facts_ok = all(
            fact in answer for fact in required_facts
        )
    else:
        facts_ok = True

    # 3. Check the expected supporting document.
    if expected_answerable:
        source_ok = expected_document in source_documents
    else:
        source_ok = len(sources) == 0

    # 4. Check response language.
    language_ok = matches_language(answer, language)

    # 5. Check the maximum source limit.
    source_limit_ok = len(sources) <= MAX_SOURCES

    checks = {
        "Answerability": answerability_ok,
        "Key facts": facts_ok,
        "Expected source": source_ok,
        "Response language": language_ok,
        "Maximum five sources": source_limit_ok,
    }

    passed = all(checks.values())

    return {
        "id": question_id,
        "question": question,
        "answer": answer,
        "sources": list(source_documents),
        "checks": checks,
        "passed": passed,
    }


def main() -> None:
    if not QUESTIONS_FILE.exists():
        raise FileNotFoundError(
            f"Questions file not found: {QUESTIONS_FILE}"
        )

    questions = json.loads(
        QUESTIONS_FILE.read_text(encoding="utf-8")
    )

    if not isinstance(questions, list) or not questions:
        raise ValueError("questions.json must contain a non-empty list.")

    print("=" * 75)
    print("TAVOR TRAIL GEAR - RAG EVALUATION")
    print("=" * 75)
    print(f"Questions loaded: {len(questions)}")
    print(f"Questions file: {QUESTIONS_FILE.name}")

    # Initialize the RAG service only once for all questions.
    rag = RAGService()

    results = []

    for question_data in questions:
        print("\n" + "=" * 75)
        print(
            f"QUESTION {question_data['id'].upper()}: "
            f"{question_data['question']}"
        )

        try:
            evaluation = evaluate_question(question_data, rag)
            results.append(evaluation)

            print(f"\nAnswer: {evaluation['answer']}")
            print(f"Sources: {evaluation['sources']}")

            for check, passed in evaluation["checks"].items():
                status = "PASS" if passed else "FAIL"
                print(f"{check}: {status}")

            print(
                "RESULT:",
                "PASS" if evaluation["passed"] else "FAIL",
            )

        except Exception as error:
            print(f"ERROR: {type(error).__name__}: {error}")

            results.append({
                "id": question_data.get("id", "unknown"),
                "checks": {},
                "passed": False,
            })

    # Calculate the overall evaluation score.
    total = len(questions)
    passed = sum(result["passed"] for result in results)
    failed = total - passed
    score = (passed / total) * 100 if total else 0

    print("\n" + "=" * 75)
    print("FINAL EVALUATION SUMMARY")
    print("=" * 75)

    for result in results:
        status = "PASS" if result["passed"] else "FAIL"
        print(f"{result['id']}: {status}")

    print("-" * 75)
    print(f"Total questions : {total}")
    print(f"Passed          : {passed}")
    print(f"Failed          : {failed}")
    print(f"Overall score   : {score:.2f}%")
    print("=" * 75)


if __name__ == "__main__":
    main()
