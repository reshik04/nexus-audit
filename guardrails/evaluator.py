# guardrails/evaluator.py

import json
import os
from groq import Groq
from dotenv import load_dotenv

load_dotenv()

client = Groq(api_key=os.environ.get("GROQ_API_KEY"))


# ─────────────────────────────────────────────
# CORE CONCEPT: We use LLaMA to evaluate LLaMA
# This is called "LLM-as-a-Judge" pattern
#
# Why? DeepEval's default uses OpenAI under the hood.
# We replace that judge with Groq's LLaMA 3.1.
# Same concept, zero cost.
#
# Interview answer: "I implemented an LLM-as-a-Judge
# evaluation pattern where a second LLaMA instance
# acts as an independent auditor of the first
# instance's outputs — checking faithfulness against
# the original source context."
# ─────────────────────────────────────────────

def evaluate_faithfulness(input_question, context, actual_output):
    """
    Checks if the agent's output is faithful to the source context.

    Faithfulness = Did the agent only use facts present in context?
    Score: 0.0 to 1.0
    1.0 = perfectly faithful
    0.0 = completely hallucinated
    """

    prompt = f"""You are an AI evaluation expert. Your job is to check if an AI's answer 
is faithful to the provided source context — meaning it only states facts 
that are actually present in the context.

QUESTION that was asked:
{input_question}

SOURCE CONTEXT (ground truth):
{context}

AI's ACTUAL OUTPUT:
{actual_output}

Evaluate faithfulness strictly. Check every claim in the output against the context.

Return ONLY this JSON:
{{
  "faithfulness_score": 0.0 to 1.0,
  "is_faithful": true or false,
  "hallucinated_claims": ["list any claims NOT supported by context"],
  "supported_claims": ["list claims that ARE supported by context"],
  "verdict": "PASS or FAIL",
  "reason": "one sentence explanation"
}}"""

    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[
            {
                "role": "system",
                "content": "You are a strict AI evaluation judge. Return only valid JSON."
            },
            {"role": "user", "content": prompt}
        ],
        temperature=0.0,  # zero temperature for consistent judgments
        max_tokens=1000
    )

    raw = response.choices[0].message.content.strip()

    # Clean markdown if present
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]

    try:
        return json.loads(raw.strip())
    except json.JSONDecodeError:
        return {
            "faithfulness_score": 0.0,
            "is_faithful": False,
            "hallucinated_claims": ["Parse error — could not evaluate"],
            "supported_claims": [],
            "verdict": "FAIL",
            "reason": "Evaluation parse failed"
        }


def evaluate_hallucination(context, actual_output):
    """
    Directly checks for hallucinated facts.
    Complementary to faithfulness — focuses specifically
    on things the AI invented that aren't in the source.
    """

    prompt = f"""You are a hallucination detection expert for legal AI systems.

SOURCE CONTEXT (what the AI was given):
{context}

AI OUTPUT (what the AI produced):
{actual_output}

Identify every specific fact, law, article number, date, or claim in the AI output
that CANNOT be verified from the source context above.

Return ONLY this JSON:
{{
  "hallucination_score": 0.0 to 1.0,
  "hallucinations_found": true or false,
  "hallucinated_items": [
    {{
      "claim": "the hallucinated claim",
      "type": "law_citation / date / number / fact / other",
      "severity": "Low / Medium / High"
    }}
  ],
  "verdict": "PASS or FAIL",
  "confidence": "Low / Medium / High"
}}"""

    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[
            {
                "role": "system",
                "content": "You are a hallucination detection judge. Return only valid JSON."
            },
            {"role": "user", "content": prompt}
        ],
        temperature=0.0,
        max_tokens=1000
    )

    raw = response.choices[0].message.content.strip()

    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]

    try:
        return json.loads(raw.strip())
    except json.JSONDecodeError:
        return {
            "hallucination_score": 1.0,
            "hallucinations_found": True,
            "hallucinated_items": [],
            "verdict": "FAIL",
            "confidence": "Low"
        }


# ─────────────────────────────────────────────
# MAIN GUARDRAIL RUNNER
# Evaluates all 3 agent outputs against source data
# ─────────────────────────────────────────────

def run_guardrail_evaluation():
    print("\n🛡️  NEXUS-AUDIT: Hallucination Guardrail Starting")
    print("=" * 60)

    # Load Module 1 output — this is our ground truth
    with open("output/structured.json", "r") as f:
        structured = json.load(f)

    # Load Module 3 output — this is what we're evaluating
    with open("output/compliance_report.json", "r") as f:
        report = json.load(f)

    # Build context string from structured clauses
    # This is the ONLY source of truth — agents should
    # only say things that exist here
    context_clauses = "\n\n".join([
        f"Section {c.get('section', 'N/A')}: {c.get('title', '')}\n{c.get('content', '')}"
        for c in structured.get("clauses", [])[:20]  # top 20 clauses
    ])

    context_flags = "\n".join(structured.get("flags", []))

    full_context = f"""
CONTRACT CLAUSES:
{context_clauses}

FLAGS FROM INGESTION:
{context_flags}

PARTIES: {', '.join(structured.get('key_parties', []))}
DATES: {', '.join(structured.get('dates_mentioned', []))}
"""

    # ── Evaluate Research Summary ──
    print("\n🔍 Evaluating Legal Research Agent output...")
    research_faith = evaluate_faithfulness(
        input_question="Summarize the key clauses and parties in this contract.",
        context=full_context,
        actual_output=report.get("research_summary", "")
    )
    research_halluc = evaluate_hallucination(
        context=full_context,
        actual_output=report.get("research_summary", "")
    )

    # ── Evaluate Risk Report ──
    print("⚠️  Evaluating Risk Auditor Agent output...")
    risk_faith = evaluate_faithfulness(
        input_question="Identify all high and medium risk clauses in this contract.",
        context=full_context,
        actual_output=report.get("risk_report", "")
    )
    risk_halluc = evaluate_hallucination(
        context=full_context,
        actual_output=report.get("risk_report", "")
    )

    # ── Build Evaluation Report ──
    eval_report = {
        "metadata": {
            "source_file": structured["metadata"]["source_file"],
            "guardrail_version": "Nexus-Audit v1.0",
            "judge_model": "llama-3.3-70b-versatile via Groq"
        },
        "evaluations": {
            "research_agent": {
                "faithfulness": research_faith,
                "hallucination": research_halluc,
                "overall_verdict": (
                    "PASS" if research_faith["verdict"] == "PASS"
                    and research_halluc["verdict"] == "PASS"
                    else "FAIL"
                )
            },
            "risk_auditor_agent": {
                "faithfulness": risk_faith,
                "hallucination": risk_halluc,
                "overall_verdict": (
                    "PASS" if risk_faith["verdict"] == "PASS"
                    and risk_halluc["verdict"] == "PASS"
                    else "FAIL"
                )
            }
        },
        "system_verdict": "",
        "flagged_hallucinations": []
    }

    # ── Collect all hallucinations found ──
    all_hallucinations = (
        research_halluc.get("hallucinated_items", []) +
        risk_halluc.get("hallucinated_items", [])
    )
    eval_report["flagged_hallucinations"] = all_hallucinations

    # ── System-level verdict ──
    all_pass = all([
        eval_report["evaluations"]["research_agent"]["overall_verdict"] == "PASS",
        eval_report["evaluations"]["risk_auditor_agent"]["overall_verdict"] == "PASS"
    ])

    eval_report["system_verdict"] = "APPROVED" if all_pass else "REVIEW REQUIRED"

    # ── Save report ──
    with open("output/eval_report.json", "w") as f:
        json.dump(eval_report, f, indent=2)

    # ── Print Summary ──
    print("\n" + "=" * 60)
    print("🛡️  GUARDRAIL EVALUATION COMPLETE")
    print("=" * 60)
    print(f"   Research Agent:    {eval_report['evaluations']['research_agent']['overall_verdict']}")
    print(f"   Risk Auditor:      {eval_report['evaluations']['risk_auditor_agent']['overall_verdict']}")
    print(f"   Hallucinations:    {len(all_hallucinations)} found")
    print(f"   System Verdict:    {eval_report['system_verdict']}")
    print(f"\n   📊 Eval report  →  output/eval_report.json")
    print("=" * 60)

    return eval_report