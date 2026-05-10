"""AI-4: RAG Evaluation Pipeline.

Evaluates RAG retrieval quality using LLM-as-judge for:
- **Relevance**: Are retrieved documents relevant to the query?
- **Faithfulness**: Is the generated answer faithful to the retrieved context?
- **Answer Quality**: Is the answer helpful, complete, and accurate?

Usage:
  POST /chatbot/evaluate  { thread_id, question, answer, contexts? }
  GET  /chatbot/evaluate/history?thread_id=...
"""

import json
import uuid
from typing import Optional, Dict, Any, List
from datetime import datetime

from langchain_core.messages import SystemMessage, HumanMessage
from logs import logger


EVALUATION_PROMPT = """You are a RAG (Retrieval Augmented Generation) evaluation expert.
Evaluate the quality of a RAG system's response on three dimensions.

## Input
- **Question**: The user's original question
- **Answer**: The AI's generated answer
- **Retrieved Contexts**: The documents/chunks retrieved by the RAG system (if provided)

## Evaluation Criteria

### 1. Relevance (1-5)
How relevant are the retrieved contexts to the question?
- 5: Perfectly relevant — contexts directly address the question
- 4: Mostly relevant — contexts are related with minor gaps
- 3: Partially relevant — some contexts are useful, others not
- 2: Barely relevant — contexts are tangentially related
- 1: Not relevant — contexts don't relate to the question

### 2. Faithfulness (1-5)
Is the answer faithful to the retrieved contexts? (No hallucination)
- 5: Completely faithful — every claim is supported by contexts
- 4: Mostly faithful — minor unsupported details
- 3: Partially faithful — some claims lack evidence
- 2: Barely faithful — significant unsupported claims
- 1: Not faithful — contradicts or ignores contexts

### 3. Answer Quality (1-5)
Is the answer helpful, complete, and well-structured?
- 5: Excellent — comprehensive, clear, well-organized
- 4: Good — covers key points with good clarity
- 3: Acceptable — addresses the question but incomplete
- 2: Poor — vague, missing important points
- 1: Very poor — unhelpful or incorrect

## Output Format
Respond with ONLY a valid JSON object (no markdown):
{
  "relevance": { "score": <1-5>, "reasoning": "<short explanation>" },
  "faithfulness": { "score": <1-5>, "reasoning": "<short explanation>" },
  "answer_quality": { "score": <1-5>, "reasoning": "<short explanation>" },
  "overall_score": <float 1.0-5.0>,
  "suggestions": "<1-2 sentences of improvement suggestions>"
}
"""


async def evaluate_rag_response(
    question: str,
    answer: str,
    contexts: Optional[List[str]] = None,
    api_key: str = "",
    provider: str = "openai",
    model_name: str = "gpt-4o-mini",
) -> Dict[str, Any]:
    """Run LLM-as-judge evaluation on a RAG response.

    Returns evaluation scores for relevance, faithfulness, and answer quality.
    """
    from .llm_factory import create_llm

    eval_input = f"""## Question
{question}

## Answer
{answer}
"""

    if contexts:
        context_text = "\n\n---\n\n".join(
            f"**Context {i+1}:**\n{ctx[:1000]}" for i, ctx in enumerate(contexts[:5])
        )
        eval_input += f"\n## Retrieved Contexts\n{context_text}\n"
    else:
        eval_input += "\n## Retrieved Contexts\n(No contexts provided — evaluate answer quality and general faithfulness only)\n"

    try:
        evaluator = create_llm(
            provider=provider,
            model_id=model_name,
            api_key=api_key,
            temperature=0.1,  # Low temp for consistent evaluation
        )

        messages = [
            SystemMessage(content=EVALUATION_PROMPT),
            HumanMessage(content=eval_input),
        ]

        response = await evaluator.ainvoke(messages)
        content = response.content.strip()

        # Parse JSON response (handle markdown code fences)
        if content.startswith("```"):
            content = content.split("\n", 1)[1].rsplit("```", 1)[0].strip()

        result = json.loads(content)

        # Validate structure
        for key in ("relevance", "faithfulness", "answer_quality"):
            if key not in result:
                result[key] = {"score": 0, "reasoning": "Not evaluated"}
            elif isinstance(result[key], (int, float)):
                result[key] = {"score": result[key], "reasoning": ""}

        if "overall_score" not in result:
            scores = [
                result["relevance"]["score"],
                result["faithfulness"]["score"],
                result["answer_quality"]["score"],
            ]
            result["overall_score"] = round(sum(scores) / len(scores), 2)

        result["evaluation_id"] = str(uuid.uuid4())[:8]
        result["evaluated_at"] = datetime.now().isoformat()
        result["model_used"] = model_name

        logger.info(
            f"RAG evaluation complete: overall={result['overall_score']}, "
            f"rel={result['relevance']['score']}, "
            f"faith={result['faithfulness']['score']}, "
            f"quality={result['answer_quality']['score']}"
        )

        return result

    except json.JSONDecodeError as e:
        logger.error(f"Failed to parse evaluation response: {e}")
        return {
            "error": "Failed to parse evaluation response",
            "raw_response": content[:500] if 'content' in dir() else "",
            "evaluation_id": str(uuid.uuid4())[:8],
            "evaluated_at": datetime.now().isoformat(),
        }
    except Exception as e:
        logger.error(f"RAG evaluation failed: {e}")
        return {
            "error": str(e),
            "evaluation_id": str(uuid.uuid4())[:8],
            "evaluated_at": datetime.now().isoformat(),
        }


async def batch_evaluate(
    qa_pairs: List[Dict[str, Any]],
    api_key: str = "",
    provider: str = "openai",
    model_name: str = "gpt-4o-mini",
) -> Dict[str, Any]:
    """Evaluate multiple Q&A pairs and return aggregate metrics.

    Each pair in `qa_pairs` should have: { question, answer, contexts? }
    """
    results = []
    for pair in qa_pairs:
        result = await evaluate_rag_response(
            question=pair["question"],
            answer=pair["answer"],
            contexts=pair.get("contexts"),
            api_key=api_key,
            provider=provider,
            model_name=model_name,
        )
        results.append(result)

    # Aggregate scores
    valid_results = [r for r in results if "error" not in r]
    if not valid_results:
        return {"error": "All evaluations failed", "results": results}

    avg_relevance = sum(r["relevance"]["score"] for r in valid_results) / len(valid_results)
    avg_faithfulness = sum(r["faithfulness"]["score"] for r in valid_results) / len(valid_results)
    avg_quality = sum(r["answer_quality"]["score"] for r in valid_results) / len(valid_results)
    avg_overall = sum(r["overall_score"] for r in valid_results) / len(valid_results)

    return {
        "total_evaluated": len(qa_pairs),
        "successful": len(valid_results),
        "failed": len(qa_pairs) - len(valid_results),
        "aggregate": {
            "relevance": round(avg_relevance, 2),
            "faithfulness": round(avg_faithfulness, 2),
            "answer_quality": round(avg_quality, 2),
            "overall": round(avg_overall, 2),
        },
        "results": results,
        "evaluated_at": datetime.now().isoformat(),
    }
