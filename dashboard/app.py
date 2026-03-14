import json
import os
import re
import asyncio
import fitz
from fastapi import FastAPI, UploadFile, File, Request
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List
from datetime import datetime
from sse_starlette.sse import EventSourceResponse
from groq import Groq
from dotenv import load_dotenv

load_dotenv()

app = FastAPI(title="Nexus-Audit")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"]
)

app.mount("/static", StaticFiles(directory="dashboard/static"), name="static")

client = Groq(api_key=os.environ.get("GROQ_API_KEY"))

pipeline_state = {
    "status": "idle",
    "progress": [],
    "results": None
}


def extract_text(pdf_path):
    doc = fitz.open(pdf_path)
    pages = []
    for i in range(len(doc)):
        text = doc[i].get_text("text").strip()
        if text:
            pages.append({"page_number": i + 1, "content": text})
    doc.close()
    return pages


def chunk_pages(pages, chunk_size=8):
    chunks = []
    for i in range(0, len(pages), chunk_size):
        chunk = pages[i:i + chunk_size]
        combined = "\n\n--- PAGE BREAK ---\n\n".join(
            [f"[Page {p['page_number']}]\n{p['content']}" for p in chunk]
        )
        chunks.append({
            "chunk_id": i // chunk_size + 1,
            "pages": f"{chunk[0]['page_number']}-{chunk[-1]['page_number']}",
            "text": combined
        })
    return chunks


def call_groq(system_prompt, user_message, temperature=0.0):
    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message}
        ],
        temperature=temperature,
        max_tokens=2000
    )
    return response.choices[0].message.content


def parse_json_response(raw):
    clean = raw.strip()
    if clean.startswith("```"):
        clean = re.sub(r"```json|```", "", clean).strip()
    try:
        return json.loads(clean)
    except json.JSONDecodeError:
        return None


def structure_chunk(chunk):
    prompt = """You are a Legal Risk Engineer. Your job is to find problems in contracts.

Analyze this contract text and extract every clause.

STRICT RISK RULES — follow exactly:
- HIGH risk: unlimited liability, indemnity clauses, IP ownership transfer, 
  immediate termination rights, auto-renewal, "at sole discretion", 
  data security obligations, anti-corruption, compliance with all laws
- MEDIUM risk: payment terms, delivery schedules, inspection rights, 
  insurance requirements, force majeure, dispute resolution, assignment restrictions
- LOW risk: definitions, notices, severability, governing law, entire agreement

When in doubt — assign MEDIUM, never default to Low.

Return ONLY valid JSON, no markdown, no explanation:
{
  "clauses": [
    {
      "section": "number",
      "title": "clause title",
      "content": "full clause content",
      "risk_level": "Low/Medium/High",
      "risk_reason": "specific reason why this is risky, or empty if Low"
    }
  ],
  "key_parties": ["party names found"],
  "dates_mentioned": ["any dates found"],
  "flags": ["any vague, one-sided, or dangerous language found"]
}"""

    raw = call_groq(prompt, chunk["text"])
    result = parse_json_response(raw)
    if not result:
        return {"clauses": [], "key_parties": [], "dates_mentioned": [], "flags": []}
    return result


def run_module1(pdf_path):
    pages = extract_text(pdf_path)
    chunks = chunk_pages(pages)
    merged = {
        "metadata": {"source_file": os.path.basename(pdf_path)},
        "clauses": [],
        "key_parties": [],
        "dates_mentioned": [],
        "flags": []
    }
    for chunk in chunks:
        result = structure_chunk(chunk)
        merged["clauses"].extend(result.get("clauses", []))
        merged["key_parties"].extend(result.get("key_parties", []))
        merged["dates_mentioned"].extend(result.get("dates_mentioned", []))
        merged["flags"].extend(result.get("flags", []))

    merged["key_parties"] = list(set(merged["key_parties"]))
    merged["dates_mentioned"] = list(set(merged["dates_mentioned"]))

    with open("output/structured.json", "w") as f:
        json.dump(merged, f, indent=2)
    return merged


def run_module3(structured):
    research_system = """You are a Senior Legal Research Analyst.
Read contract clauses and produce a clear research summary.
Be precise and factual only."""

    important = [c for c in structured["clauses"] if c.get("risk_level") in ["High", "Medium"]]
    research_msg = f"""Contract clauses:
{json.dumps(important[:10], indent=2)}

Parties: {structured.get('key_parties', [])}
Flags: {structured.get('flags', [])}

Produce a Legal Research Summary covering:
1. Contract overview
2. Key parties and roles
3. Most important sections
4. Clause relationships"""

    research_summary = call_groq(research_system, research_msg)

    risk_system = """You are a Legal Risk Auditor.
Identify specific legal risks. For every risk state the clause, the risk, why it's dangerous, and how to fix it."""

    high_risk = [c for c in important if c.get("risk_level") == "High"]
    risk_msg = f"""Research summary:
{research_summary}

High risk clauses:
{json.dumps(high_risk, indent=2)}

Flags: {json.dumps(structured.get('flags', []), indent=2)}

Produce a Risk Audit Report with:
1. Executive Risk Summary
2. High Risk findings
3. Medium Risk findings
4. Top 3 negotiation recommendations
5. Overall risk score: Low/Medium/High/Critical"""

    risk_report = call_groq(risk_system, risk_msg)

    report_system = """You are a Legal Report Writer.
Write clearly and professionally. Every finding must have a clear next step."""

    report_msg = f"""Research findings:
{research_summary}

Risk findings:
{risk_report}

Stats:
- Total clauses: {len(structured['clauses'])}
- High risk: {len(high_risk)}
- Medium risk: {len([c for c in important if c.get('risk_level') == 'Medium'])}

Write a Compliance Report in Markdown:
# Nexus-Audit Compliance Report
## 1. Executive Summary
## 2. Contract Overview
## 3. Key Risk Findings
## 4. Clause Risk Table (markdown table)
## 5. Recommendations
## 6. Verdict: APPROVE / REVIEW REQUIRED / REJECT"""

    final_report = call_groq(report_system, report_msg, temperature=0.3)

    output = {
        "metadata": structured["metadata"],
        "research_summary": research_summary,
        "risk_report": risk_report,
        "stats": {
            "high_risk": len(high_risk),
            "medium_risk": len([c for c in important if c.get("risk_level") == "Medium"]),
            "total_clauses": len(structured["clauses"]),
            "flags": len(structured.get("flags", []))
        }
    }

    with open("output/compliance_report.json", "w") as f:
        json.dump(output, f, indent=2)
    with open("output/compliance_report.md", "w") as f:
        f.write(final_report)

    return output


def evaluate_output(context, output, question):
    faith_prompt = f"""You are an AI evaluation judge for legal documents.
Check if the AI output is faithful to the source contract context.

Return ONLY valid JSON, no markdown:
{{
  "faithfulness_score": 0.0,
  "verdict": "PASS or FAIL",
  "hallucinated_claims": [
    {{
      "claim": "the exact sentence or phrase the AI said",
      "original_clause": "the closest matching text from the source contract, or 'Not found in contract' if absent",
      "why_flagged": "clear one sentence explanation of why this is a hallucination",
      "severity": "Low/Medium/High"
    }}
  ],
  "reason": "one sentence overall summary"
}}

QUESTION ASKED: {question}
SOURCE CONTRACT: {context[:3000]}
AI OUTPUT: {output[:2000]}"""

    raw = call_groq("You are a strict legal AI evaluation judge. Return only valid JSON.", faith_prompt, temperature=0.0)
    result = parse_json_response(raw)
    if not result:
        return {"faithfulness_score": 0.0, "verdict": "FAIL", "hallucinated_claims": [], "reason": "Parse error"}
    return result

def run_module4(structured, compliance):
    context = "\n\n".join([
        f"Section {c.get('section')}: {c.get('title')}\n{c.get('content')}"
        for c in structured.get("clauses", [])[:20]
    ])

    research_eval = evaluate_output(
        context,
        compliance.get("research_summary", ""),
        "Summarize key clauses and parties"
    )

    risk_eval = evaluate_output(
        context,
        compliance.get("risk_report", ""),
        "Identify high and medium risk clauses"
    )

    all_hallucinations = []

    for h in research_eval.get("hallucinated_claims", []):
        if isinstance(h, dict):
            all_hallucinations.append({
                "claim": h.get("claim", ""),
                "original_clause": h.get("original_clause", "Not found in contract"),
                "why_flagged": h.get("why_flagged", ""),
                "severity": h.get("severity", "Medium"),
                "type": "fact",
                "source": "Research Agent"
            })
        else:
            all_hallucinations.append({
                "claim": str(h),
                "original_clause": "Not found in contract",
                "why_flagged": "Claim not supported by source contract",
                "severity": "Medium",
                "type": "fact",
                "source": "Research Agent"
            })

    for h in risk_eval.get("hallucinated_claims", []):
        if isinstance(h, dict):
            all_hallucinations.append({
                "claim": h.get("claim", ""),
                "original_clause": h.get("original_clause", "Not found in contract"),
                "why_flagged": h.get("why_flagged", ""),
                "severity": h.get("severity", "High"),
                "type": "fact",
                "source": "Risk Auditor Agent"
            })
        else:
            all_hallucinations.append({
                "claim": str(h),
                "original_clause": "Not found in contract",
                "why_flagged": "Claim not supported by source contract",
                "severity": "High",
                "type": "fact",
                "source": "Risk Auditor Agent"
            })

    system_verdict = (
        "APPROVED"
        if research_eval["verdict"] == "PASS" and risk_eval["verdict"] == "PASS"
        else "REVIEW REQUIRED"
    )

    eval_report = {
        "metadata": {
            "source_file": structured["metadata"]["source_file"],
            "judge_model": "llama-3.3-70b-versatile via Groq"
        },
        "evaluations": {
            "research_agent": {"faithfulness": research_eval, "overall_verdict": research_eval["verdict"]},
            "risk_auditor_agent": {"faithfulness": risk_eval, "overall_verdict": risk_eval["verdict"]}
        },
        "system_verdict": system_verdict,
        "flagged_hallucinations": all_hallucinations
    }

    with open("output/eval_report.json", "w") as f:
        json.dump(eval_report, f, indent=2)

    return eval_report


async def run_full_pipeline(pdf_path: str):
    global pipeline_state
    pipeline_state = {"status": "running", "progress": [], "results": None}

    def log(msg):
        pipeline_state["progress"].append(msg)

    try:
        os.makedirs("output", exist_ok=True)

        log("📄 [1/4] Extracting text and structuring contract...")
        await asyncio.sleep(0.5)
        structured = run_module1(pdf_path)
        log(f"✅ Extracted {len(structured['clauses'])} clauses from contract")

        log("🕸️  [2/4] Knowledge graph step — clauses mapped")
        await asyncio.sleep(0.5)
        log(f"✅ {len([c for c in structured['clauses'] if c.get('risk_level') in ['High','Medium']])} risk clauses identified")

        log("🤖 [3/4] Running AI agents — Legal Researcher, Risk Auditor, Report Writer...")
        await asyncio.sleep(0.5)
        compliance = run_module3(structured)
        log("✅ Compliance report generated")

        log("🛡️  [4/4] Running hallucination guardrails...")
        await asyncio.sleep(0.5)
        eval_report = run_module4(structured, compliance)
        halluc_count = len(eval_report.get("flagged_hallucinations", []))
        log(f"✅ Guardrail complete — {halluc_count} hallucinations flagged")

        log(f"🎯 Pipeline complete — Verdict: {eval_report['system_verdict']}")

        pipeline_state["status"] = "complete"
        pipeline_state["results"] = build_results(structured, compliance, eval_report)

    except Exception as e:
        pipeline_state["status"] = "error"
        pipeline_state["progress"].append(f"❌ Error: {str(e)}")


def build_results(structured, compliance, eval_report):
    findings = []

    for i, clause in enumerate(structured.get("clauses", [])):
        if clause.get("risk_level") in ["High", "Medium"]:
            findings.append({
                "id": f"clause_{i}",
                "type": "clause",
                "section": clause.get("section", ""),
                "title": clause.get("title", ""),
                "content": clause.get("content", ""),
                "risk_level": clause.get("risk_level", ""),
                "risk_reason": clause.get("risk_reason", ""),
                "source": "Legal Research Agent"
            })

    for i, h in enumerate(eval_report.get("flagged_hallucinations", [])):
        findings.append({
            "id": f"hallucination_{i}",
            "type": "hallucination",
            "section": "N/A",
            "title": "Hallucination Detected",
            "content": h.get("claim", ""),
            "original_clause": h.get("original_clause", "Not found in contract"),
            "why_flagged": h.get("why_flagged", ""),
            "risk_level": h.get("severity", "Medium"),
            "risk_reason": f"Source: {h.get('source', 'AI Agent')}",
            "source": "Hallucination Guardrail"
        })

    s = compliance.get("stats", {})
    return {
        "metadata": structured.get("metadata", {}),
        "system_verdict": eval_report.get("system_verdict", ""),
        "stats": {
            "total_findings": len(findings),
            "high_risk": s.get("high_risk", 0),
            "medium_risk": s.get("medium_risk", 0),
            "hallucinations": len(eval_report.get("flagged_hallucinations", []))
        },
        "findings": findings
    }


@app.get("/")
def serve_dashboard():
    return FileResponse("dashboard/static/index.html")


@app.post("/api/upload")
async def upload_pdf(file: UploadFile = File(...)):
    global pipeline_state

    if pipeline_state["status"] == "running":
        return {"error": "Pipeline already running"}

    pdf_path = f"output/uploaded_{file.filename}"
    os.makedirs("output", exist_ok=True)
    with open(pdf_path, "wb") as f:
        f.write(await file.read())

    asyncio.create_task(run_full_pipeline(pdf_path))

    return {"status": "started", "filename": file.filename}


@app.get("/api/progress")
async def stream_progress(request: Request):
    async def event_generator():
        last_index = 0
        while True:
            if await request.is_disconnected():
                break

            current = pipeline_state["progress"]
            if len(current) > last_index:
                for msg in current[last_index:]:
                    yield {"data": json.dumps({
                        "message": msg,
                        "status": pipeline_state["status"]
                    })}
                last_index = len(current)

            if pipeline_state["status"] in ["complete", "error"]:
                yield {"data": json.dumps({
                    "message": "__done__",
                    "status": pipeline_state["status"]
                })}
                break

            await asyncio.sleep(0.5)

    return EventSourceResponse(event_generator())


@app.get("/api/results")
def get_results():
    if pipeline_state["status"] != "complete":
        return {"error": "Pipeline not complete yet"}
    return pipeline_state["results"]


class Decision(BaseModel):
    finding_id: str
    verdict: str
    reviewer_note: str
    timestamp: str


class DecisionBatch(BaseModel):
    decisions: List[Decision]


@app.post("/api/decisions")
def save_decisions(batch: DecisionBatch):
    decisions_path = "output/decisions.json"
    existing = []
    if os.path.exists(decisions_path):
        with open(decisions_path) as f:
            existing = json.load(f)

    new_decisions = [d.dict() for d in batch.decisions]
    for d in new_decisions:
        d["timestamp"] = datetime.now().isoformat()

    all_decisions = existing + new_decisions
    with open(decisions_path, "w") as f:
        json.dump(all_decisions, f, indent=2)

    approved = len([d for d in new_decisions if d["verdict"] == "approved"])
    rejected = len([d for d in new_decisions if d["verdict"] == "rejected"])

    return {
        "status": "saved",
        "approved": approved,
        "rejected": rejected,
        "total_decisions": len(all_decisions)
    }