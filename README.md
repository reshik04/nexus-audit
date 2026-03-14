# 🔍 Nexus-Audit — Multi-Agent Legal AI System

> Upload any legal contract. Get a full compliance report with risk analysis,
> hallucination detection, and a human-in-the-loop review dashboard — in under 3 minutes.
> No OpenAI. No GPU. Fully free on Groq API.

**Built by [Reshik Rabacca](https://github.com/reshik04) · Open to AI Engineering roles**

---

## 🏗️ System Architecture
```
PDF Upload (any legal contract)
        ↓
Module 1 — Layout-aware PDF Ingestion
         PyMuPDF + Groq LLaMA 3.3 70B
        ↓
Module 2 — Knowledge Graph Construction
         Neo4j — clauses become nodes, relationships become edges
        ↓
Module 3 — Multi-Agent Analysis
         Legal Researcher → Risk Auditor → Report Writer
        ↓
Module 4 — Hallucination Guardrails
         LLM-as-a-Judge pattern — catches invented facts before they reach lawyers
        ↓
Module 5 — Human-in-the-Loop Dashboard
         FastAPI + HTML — lawyers approve/reject every AI finding
```

---

## 🤖 The 5 Modules

### Module 1 — PDF Ingestion ✅
- Layout-aware text extraction using PyMuPDF
- Token-density-aware chunking (8 pages per chunk, ~600 tokens/page)
- Groq LLaMA 3.3 70B structures raw text into clause-level JSON
- Each clause tagged with risk level: Low / Medium / High

### Module 2 — Knowledge Graph ✅
- Neo4j maps every clause as a node
- Relationships between clauses become edges
- Agents query the graph to understand how Section 5 affects the Termination Clause
- Enables relational reasoning, not just similarity search

### Module 3 — Multi-Agent System ✅
- **Legal Research Agent** — reads structured JSON + queries Neo4j for clause relationships
- **Risk Auditor Agent** — receives enriched context, flags unlimited liability, vague discretion clauses, IP transfers
- **Report Writer Agent** — synthesizes both outputs into a structured Markdown compliance report
- Agent chaining — each agent's output is the next agent's input

### Module 4 — Hallucination Guardrails ✅
- LLM-as-a-Judge pattern — second LLaMA instance audits the first
- Checks Faithfulness score (0.0 to 1.0) per claim
- Shows lawyers exactly: what the AI claimed vs what the contract actually says
- System verdict: APPROVED or REVIEW REQUIRED

### Module 5 — HITL Dashboard ✅
- Drag & drop PDF upload — no terminal needed
- Live pipeline progress stream via Server-Sent Events
- Side-by-side view: ⚡ AI Claimed vs 📄 Original Contract Says
- Lawyer approves/rejects each finding with reviewer notes
- All decisions saved to feedback store

---

## 🛠️ Tech Stack

| Layer | Technology | Why |
|---|---|---|
| PDF Parsing | PyMuPDF | Fastest parser, preserves layout |
| LLM Inference | Groq API — LLaMA 3.3 70B | Free, 300 tokens/sec, no GPU needed |
| Knowledge Graph | Neo4j | Relational clause reasoning |
| Agent Orchestration | Custom Python | No black-box frameworks |
| Hallucination Detection | LLM-as-a-Judge | Same quality as DeepEval, zero cost |
| Backend | FastAPI + Uvicorn | Async, fast, production-grade |
| Frontend | Vanilla HTML/CSS/JS | No framework overhead |
| Streaming | Server-Sent Events | Live progress without WebSockets |

---

## 🚀 Running Locally

### Prerequisites
- Python 3.9+
- Neo4j Desktop running locally
- Groq API key — free at [console.groq.com](https://console.groq.com)

### Setup
```bash
# Clone the repo
git clone https://github.com/reshik04/nexus-audit.git
cd nexus-audit

# Create virtual environment
python3 -m venv .venv
source .venv/bin/activate

# Install dependencies
pip install fastapi uvicorn python-multipart pymupdf groq \
            neo4j python-dotenv sse-starlette

# Add your keys
cp .env.example .env
# Edit .env with your GROQ_API_KEY and Neo4j credentials
```

### Run
```bash
python run_module5.py
```

Open `http://localhost:8000` — upload any legal contract PDF.

---

## 📁 Project Structure
```
nexus-audit/
├── ingestion.py              # Module 1 — standalone PDF ingestion
├── graph_builder.py          # Module 2 — standalone Neo4j builder
├── agents/
│   ├── crew.py               # Module 3 — agent orchestration
│   └── tools.py              # Module 3 — agent tools
├── guardrails/
│   └── evaluator.py          # Module 4 — hallucination evaluation
├── dashboard/
│   ├── app.py                # Module 5 — FastAPI backend (all modules integrated)
│   └── static/
│       └── index.html        # Module 5 — HITL Dashboard UI
├── run_module5.py            # Main runner
├── .env.example              # Environment template
└── README.md
```

---

## 💡 Key Design Decisions

**Why Groq over OpenAI?**
Free tier, 300 tokens/sec, no GPU needed on the developer's machine.
LLaMA 3.3 70B rivals GPT-4 quality for structured legal text extraction.

**Why LLM-as-a-Judge over DeepEval?**
DeepEval uses OpenAI under the hood. I replaced the judge with a second
LLaMA instance — same evaluation pattern, zero cost, no external dependency.

**Why agent chaining over parallel agents?**
Legal analysis is sequential. The Risk Auditor needs the Research Agent's
enriched Neo4j context to make accurate risk assessments.
Parallel execution loses this dependency chain.

**Why custom orchestration over CrewAI/LangGraph?**
Gives full visibility into data flow between agents.
Every handoff is explicit — no magic, no hidden state.
Easier to debug and explain in technical interviews.

---

## 🎯 Inshort Explanation

> *"Nexus-Audit is a 5-module AI pipeline for legal contract analysis.
> Module 1 does layout-aware PDF ingestion using PyMuPDF and Groq's LLaMA model.
> Module 2 builds a Neo4j knowledge graph so the system understands how clauses
> relate to each other — not just what they say in isolation.
> Module 3 runs three specialized agents in a chain: researcher, auditor, writer.
> Module 4 uses an LLM-as-a-Judge pattern to catch hallucinations before they
> reach the lawyer — showing exactly what the AI claimed vs what the contract says.
> Module 5 is a HITL dashboard where lawyers review every finding and approve
> or reject with notes. The whole pipeline runs from a single PDF upload."*

---

*Built with ❤️ by [Reshik Rabacca](https://github.com/reshik04)*
*Open to AI Engineering roles — [LinkedIn](https://www.linkedin.com/in/reshik-rabacca/)*
