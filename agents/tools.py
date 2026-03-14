# agents/tools.py

import json
import os
from neo4j import GraphDatabase
from groq import Groq
from dotenv import load_dotenv

load_dotenv()

client = Groq(api_key=os.environ.get("GROQ_API_KEY"))

# ─────────────────────────────────────────────
# TOOL 1: Load structured.json from Module 1
# This is the Research Agent's primary data source
# ─────────────────────────────────────────────

def load_structured_contract(path):

    with open(path) as f:
        data = json.load(f)

    # If ingestion returned {"clauses": [...]}
    if isinstance(data, dict) and "clauses" in data:
        contract_data = {
            "metadata": {"source_file": "contract.pdf"},
            "clauses": data["clauses"],
            "flags": [],
            "key_parties": [],
            "dates_mentioned": []
        }

    # If ingestion returned a plain list
    elif isinstance(data, list):
        contract_data = {
            "metadata": {"source_file": "contract.pdf"},
            "clauses": data,
            "flags": [],
            "key_parties": [],
            "dates_mentioned": []
        }

    else:
        contract_data = data

    print("✅ Loaded contract")

    return contract_data


# ─────────────────────────────────────────────
# TOOL 2: Query Neo4j for clause relationships
# This is what makes Module 3 actually use Module 2
# ─────────────────────────────────────────────

def query_related_clauses(section_title, top_n=5):
    """
    Queries Neo4j to find clauses related to a given section.
    
    Interview point: "Agents don't just read flat text —
    they traverse the knowledge graph to understand how
    one clause affects another."
    """
    driver = GraphDatabase.driver(
        os.environ.get("NEO4J_URI"),
        auth=(
            os.environ.get("NEO4J_USER"),
            os.environ.get("NEO4J_PASSWORD")
        )
    )

    query = """
    MATCH (c:Clause)
    WHERE toLower(c.title) CONTAINS toLower($keyword)
    OPTIONAL MATCH (c)-[:RELATED_TO]->(related:Clause)
    RETURN c.section AS section,
           c.title AS title,
           c.risk_level AS risk_level,
           collect(related.title) AS related_clauses
    LIMIT $top_n
    """

    results = []
    with driver.session() as session:
        records = session.run(query, keyword=section_title, top_n=top_n)
        for record in records:
            results.append({
                "section": record["section"],
                "title": record["title"],
                "risk_level": record["risk_level"],
                "related_clauses": record["related_clauses"]
            })

    driver.close()

    if not results:
        print(f"⚠️  No Neo4j results for '{section_title}', using JSON fallback")

    return results


# ─────────────────────────────────────────────
# TOOL 3: The core LLM call — used by all 3 agents
# Each agent has a different system prompt + context
# ─────────────────────────────────────────────

def call_groq(system_prompt, user_message, temperature=0.2):
    """
    Core Groq API call. All 3 agents use this same
    function but with different prompts — clean separation.
    """
    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user",   "content": user_message}
        ],
        temperature=temperature,
        max_tokens=2000
    )
    return response.choices[0].message.content