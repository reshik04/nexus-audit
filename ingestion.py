import fitz
import json
import os
from groq import Groq
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Initialize Groq client
client = Groq(api_key=os.environ.get("GROQ_API_KEY"))


# ------------------------------------
# Stage 1: Extract text from PDF
# ------------------------------------
def extract_text_from_pdf(pdf_path):

    doc = fitz.open(pdf_path)
    pages = []

    for page_num in range(len(doc)):

        page = doc[page_num]
        text = page.get_text("text")

        if text.strip():
            pages.append({
                "page_number": page_num + 1,
                "content": text.strip()
            })

    doc.close()

    print(f"Extracted {len(pages)} pages")

    return pages


# ------------------------------------
# Stage 2: Smart Chunking
# ------------------------------------
def chunk_pages(pages, chunk_size=8):

    chunks = []

    for i in range(0, len(pages), chunk_size):

        chunk = pages[i:i + chunk_size]

        combined_text = "\n\n--- PAGE BREAK ---\n\n".join(
            [f"[Page {p['page_number']}]\n{p['content']}" for p in chunk]
        )

        chunks.append({
            "chunk_id": i // chunk_size + 1,
            "pages": f"{chunk[0]['page_number']}-{chunk[-1]['page_number']}",
            "text": combined_text
        })

    print(f"Created {len(chunks)} chunks")

    return chunks


# ------------------------------------
# Stage 3: LLM Structuring
# ------------------------------------
def structure_chunk_with_llm(chunk):

    prompt = f"""
You are a legal document analysis AI.

Analyze the contract text below and extract structured information.

Return ONLY valid JSON.

CONTRACT TEXT:
{chunk['text']}

Return this schema:

{{
 "clauses":[
   {{
    "section":"",
    "title":"",
    "content":"",
    "risk_level":"Low/Medium/High"
   }}
 ],
 "key_parties":[],
 "dates_mentioned":[],
 "flags":[]
}}
"""

    try:
        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[
                {"role": "system", "content": "Return only JSON."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.1,
            max_tokens=2000
        )

        result = response.choices[0].message.content
        return result

    except Exception as e:
        print("LLM Error:", e)
        return "{}"

# ------------------------------------
# Main Pipeline
# ------------------------------------
def run_pipeline(pdf_path):

    pages = extract_text_from_pdf(pdf_path)

    chunks = chunk_pages(pages)

    results = []

    for chunk in chunks:

        print(f"Processing chunk {chunk['chunk_id']}...")

        response = structure_chunk_with_llm(chunk)

        results.append(response)

    print("\nAI Results Preview:\n")
    print(results[0][:800])

    # Save results
    with open("output/structured.json", "w") as f:
        json.dump(results, f, indent=2)

    print("\nResults saved to output/structured.json")

# ------------------------------------
# Run Script
# ------------------------------------
if __name__ == "__main__":
    run_pipeline("sample_contract.pdf")