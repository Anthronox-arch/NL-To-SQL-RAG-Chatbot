import os
import re
from rag import retrieve_relevant_chunks
from google import genai

client = genai.Client(api_key = os.getenv("GEMINI_API_KEY"))

def classify_question(question):
    prompt = f"""Classify the following user question into exactly one category.

Respond with ONLY one word: either SQL or CONCEPTUAL.

- SQL: the question asks for data, numbers, counts, totals, or specific records
  from a database (e.g. "how many customers are in Germany", "total revenue in 2010").
- CONCEPTUAL: the question asks for an explanation, reasoning, or "why" behind
  a design decision, data quirk, or process (e.g. "why do some orders have no customer").

Question: {question}
"""
    try:
        response = client.models.generate_content(
            model = "gemini-flash-latest",
            contents = prompt,
            )

    except Exception as e:
        print(f"[LLM Error] Could not classify question: {e}")
        return "SQL"

    label = response.text.strip().upper()
    if "CONCEPTUAL" in label:
        return "CONCEPTUAL"
    return "SQL"

def answer_conceptual_question(question):
    chunks = retrieve_relevant_chunks(question, top_k = 3)
    context = "\n\n".join(chunks)

    prompt = f"""Answer the user's question using ONLY the context below, taken
from this project's README. If the context doesn't contain a real answer,
say so honestly rather than guessing. Don't say "According to given context".


Context:
{context}

Question: {question}
"""

    try:
        response = client.models.generate_content(
            model = "gemini-flash-latest",
            contents = prompt,
            )

    except Exception as e:
        print(f"[LLM Error] Could not answer question: {e}")
        return None

    return response.text.strip()

def generate_sql(question, schema_text, business_rules):
    prompt = f"""You are a MySQL expert. Given the schema and business rules below,
write a single MySQL SELECT query that answers the user's question.

Respond with ONLY the raw SQL query. No explanation, no markdown code fences,
no semicolon-separated multiple statements.

Schema:
{schema_text}

{business_rules}

Question: {question}
"""

    try:
        response = client.models.generate_content(
            model = "gemini-flash-latest",
            contents = prompt
            )

    except Exception as e:
        print(f"[LLM Error] Could not reach Gemini: {e}")
        return None

    raw_text = response.text
    sql = extract_sql(raw_text)
    return sql

def extract_sql(raw_text):
    cleaned = raw_text.strip()
    cleaned = re.sub(r"^'''sql\s*|^'''\s*|'''$", "", cleaned, flags = re.MULTILINE)
    return cleaned.strip()
        
