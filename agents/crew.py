# agents/crew.py

import json
import os
from dotenv import load_dotenv

from agents.tools import (
    load_structured_contract,
    query_related_clauses,
    call_groq
)

load_dotenv()


# ----------------------------------------------------
# AGENT 1 — Legal Research Agent
# ----------------------------------------------------

def legal_research_agent(contract_data):

    print("\n" + "="*60)
    print("🔍 AGENT 1: Legal Research Agent — Starting")
    print("="*60)

    important_clauses = [
    c for c in contract_data["clauses"]
    if isinstance(c, dict) and c.get("risk_level") in ["High", "Medium"]
]

    enriched_clauses = []

    for clause in important_clauses[:10]:

        related = query_related_clauses(
            clause.get("title", "")
        )

        enriched_clauses.append({
            **clause,
            "related_clauses_from_graph": related
        })

    system_prompt = """
You are a Senior Legal Research Analyst.
Analyze contract clauses and produce a clear research summary.
Focus on:
- what the contract is about
- key parties
- important sections
- clause relationships
"""

    user_message = f"""
Important clauses:

{json.dumps(enriched_clauses, indent=2)}

Contract metadata:
Parties: {contract_data.get('key_parties', [])}
Dates: {contract_data.get('dates_mentioned', [])}

Write a structured research summary.
"""

    research_summary = call_groq(system_prompt, user_message)

    print("✅ Legal Research Agent Complete")
    print(f"Clauses analyzed: {len(enriched_clauses)}")

    return {
        "enriched_clauses": enriched_clauses,
        "research_summary": research_summary
    }


# ----------------------------------------------------
# AGENT 2 — Risk Auditor
# ----------------------------------------------------

def risk_auditor_agent(research_output, contract_data):

    print("\n" + "="*60)
    print("⚠️ AGENT 2: Risk Auditor Agent — Starting")
    print("="*60)

    flags = contract_data.get("flags", [])

    high_risk = [
        c for c in research_output["enriched_clauses"]
        if c.get("risk_level") == "High"
    ]

    system_prompt = """
You are a Legal Risk Auditor.
Identify legal risks in the clauses.
Explain clearly:
- which clause
- what risk
- why it is dangerous
- negotiation suggestion
"""

    user_message = f"""
Research summary:

{research_output['research_summary']}

High risk clauses:
{json.dumps(high_risk, indent=2)}

Flags from ingestion:
{json.dumps(flags, indent=2)}

Produce a Risk Audit Report.
"""

    risk_report = call_groq(system_prompt, user_message)

    print("✅ Risk Auditor Agent Complete")

    return {
        "high_risk_count": len(high_risk),
        "medium_risk_count": len([
            c for c in research_output["enriched_clauses"]
            if c.get("risk_level") == "Medium"
        ]),
        "risk_report": risk_report
    }


# ----------------------------------------------------
# AGENT 3 — Report Writer
# ----------------------------------------------------

def report_writer_agent(research_output, risk_output, contract_data):

    print("\n" + "="*60)
    print("📝 AGENT 3: Report Writer Agent — Starting")
    print("="*60)

    system_prompt = """
You are a Legal Compliance Report Writer.
Write a professional legal report for executives.
Use clear headings and structured markdown.
"""

    user_message = f"""
Research findings:
{research_output['research_summary']}

Risk findings:
{risk_output['risk_report']}

Contract stats:
Total clauses: {len(contract_data['clauses'])}
High risk: {risk_output['high_risk_count']}
Medium risk: {risk_output['medium_risk_count']}
Flags: {len(contract_data.get('flags', []))}

Write a full compliance report.
"""

    final_report_md = call_groq(system_prompt, user_message)

    print("✅ Report Writer Agent Complete")

    return {
        "final_report_markdown": final_report_md
    }


# ----------------------------------------------------
# CREW ORCHESTRATOR
# ----------------------------------------------------

def run_crew(json_path="output/structured.json"):

    print("\n🚀 NEXUS-AUDIT STARTING")
    print("="*60)

    contract_data = load_structured_contract(json_path)

    research_output = legal_research_agent(contract_data)

    risk_output = risk_auditor_agent(
        research_output,
        contract_data
    )

    report_output = report_writer_agent(
        research_output,
        risk_output,
        contract_data
    )

    os.makedirs("output", exist_ok=True)

    full_output = {
        "metadata": contract_data["metadata"],
        "research_summary": research_output["research_summary"],
        "risk_report": risk_output["risk_report"]
    }

    with open("output/compliance_report.json", "w") as f:
        json.dump(full_output, f, indent=2)

    with open("output/compliance_report.md", "w") as f:
        f.write(report_output["final_report_markdown"])

    print("\n" + "="*60)
    print("🎉 ALL AGENTS FINISHED")
    print("Report saved:")
    print("output/compliance_report.json")
    print("output/compliance_report.md")
    print("="*60)

    return full_output


# ----------------------------------------------------
# RUN SCRIPT
# ----------------------------------------------------

if __name__ == "__main__":
    run_crew()