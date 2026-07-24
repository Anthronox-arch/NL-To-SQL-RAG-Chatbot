# Natural-Language-to-SQL Chat Interface with RAG

A conversational analytics tool that lets you ask plain-English questions about a real retail
transactions database and get back either a live, generated SQL query and its result, or a
grounded explanation of the data's design — all served through a FastAPI backend with a
Streamlit frontend.

Built on top of the [Retail Sales Analytics](https://github.com/Anthronox-arch/Retail-Sale-Analytics)
MySQL database (customers, products, invoices, invoice_items — 1M+ real transaction rows).

---

## What it does

Ask a question like:

- **"What is the total revenue from customers in the United Kingdom?"** → generates a validated
  SQL query, executes it against the real database, and returns the result.
- **"Why do some orders have no customer attached?"** → retrieves the relevant section of the
  source project's README and answers using that context — no SQL involved.

The system automatically classifies which of these two a question is, and routes it accordingly.

---

## Architecture

```
User question
     │
     ▼
Question classifier (Gemini) ── SQL or CONCEPTUAL?
     │                                  │
     ▼                                  ▼
Schema-aware SQL generation      RAG retrieval over README
     │                                  │
     ▼                                  ▼
Validation layer (sqlglot)       Grounded LLM answer
     │
     ▼
Read-only MySQL execution
```

**Two independent safety layers protect the database:**
1. **Application-level validation** — generated SQL is parsed into an AST (via `sqlglot`), and
   rejected unless it is a single, well-formed `SELECT` statement referencing only whitelisted
   tables and real columns (resolved through correct table-alias tracking, not text guessing).
2. **Database-level enforcement** — the app connects as a dedicated MySQL user with `SELECT`-only
   grants on exactly four whitelisted tables, so even a bug in the validator cannot cause data loss.

---

## Key design decisions

| Decision | Reasoning |
|---|---|
| Whitelist tables/columns, not blacklist dangerous keywords | A blacklist requires anticipating every attack; a whitelist fails safe by default |
| Structural SQL parsing (`sqlglot`) over regex/keyword checks | Regex can't reliably resolve table aliases or reject non-`SELECT` statements without false positives |
| Two independent safety layers (app + DB user) | Defense in depth — no single point of failure protects the real data |
| Structural schema info fetched live from `INFORMATION_SCHEMA` | Never drifts out of sync with the real database, unlike a hand-written schema description |
| Business rules (nullable FKs, cancelled-order flags, etc.) kept as a static prompt block | Small, near-universally relevant to every query — not worth the overhead of retrieval |
| RAG (chunk → embed → retrieve) used only for conceptual "why" questions | The full README is large and mostly irrelevant per question — retrieval keeps prompts small and relevant |
| Strict LLM output instructions + defensive parsing, always both | Clear instructions reduce messy output; parsing catches it anyway when the model doesn't comply |
| Fail-safe default routes ambiguous classification to the SQL path | That path already has a validator to gracefully reject nonsense; the conceptual path would just return unhelpful filler |

---

## Tech stack

- **FastAPI** — backend API (single `POST /ask` endpoint)
- **Streamlit** — interactive frontend, calling the FastAPI backend over HTTP
- **MySQL 8.0** — the underlying Retail Sales Analytics database
- **Google Gemini API** (`gemini-flash-latest`, `gemini-embedding-001`) — SQL generation, question
  classification, conceptual answers, and embeddings
- **ChromaDB** — local persistent vector store for RAG retrieval over the source project's README
- **sqlglot** — SQL parsing for structural validation and alias resolution

---

## Project structure

```
├── api.py                 # FastAPI app — the single /ask endpoint, routing logic
├── app.py                  # Streamlit frontend
├── db.py                   # MySQL connection handling
├── schema_generator.py      # Live schema introspection + table/column whitelisting
├── llm.py                  # SQL generation, question classification, conceptual answers
├── validator.py             # SQL safety validation (statement type, tables, columns)
├── rag.py                   # README chunking, embedding, and retrieval
├── build_store.py           # One-time script to populate the vector store
└── README.md
```

---

## Setup

1. Clone this repo and create a virtual environment:
   ```
   python -m venv venv
   venv\Scripts\activate      # Windows
   pip install -r requirements.txt
   ```

2. Create a `.env` file (never committed) with:
   ```
   DB_HOST=localhost
   DB_USER=your_readonly_mysql_user
   DB_PASSWORD=your_password
   DB_NAME=retail_sale_analytics
   GEMINI_API_KEY=your_key
   ```

3. Build the vector store (one-time, or whenever the README changes):
   ```
   python build_store.py
   ```

4. Run the backend and frontend in two separate terminals:
   ```
   uvicorn api:app --reload
   streamlit run app.py
   ```

---

## Security note

The MySQL user configured in `.env` should have **`SELECT`-only** privileges on the four
whitelisted tables — never a full-access account. This is what makes the database-level safety
layer meaningful; see the Architecture section above.

---

## Related project

The MySQL database this project queries was designed and built from scratch in
[Retail Sales Analytics](https://github.com/Anthronox-arch/Retail-Sale-Analytics) — schema design,
normalization, ETL staging, and diagnostic data validation over a 1M+-row real-world dataset.
