from fastapi import FastAPI
from pydantic import BaseModel
import os
from dotenv import load_dotenv

from db import get_connection
from schema_generator import get_schema_description, get_table_columns, BUSINESS_RULES
from llm import generate_sql, classify_question, answer_conceptual_question
from validator import validate_sql, SQLValidationError

load_dotenv()
app = FastAPI()

class QuestionRequest(BaseModel):
    question: str


@app.post("/ask")
def ask(request: QuestionRequest):
    question = request.question

    conn = get_connection()
    cursor = conn.cursor()
    schema_text = get_schema_description(cursor, os.getenv("DB_NAME"))
    table_columns = get_table_columns(cursor, os.getenv("DB_NAME"))
    category = classify_question(question)

    if category == "CONCEPTUAL":
        answer = answer_conceptual_question(question)
        cursor.close()
        conn.close()
        return {"type": "conceptual", "answer": answer}

    sql = generate_sql(question, schema_text, BUSINESS_RULES)

    try:
        safe_sql = validate_sql(sql, table_columns)
        cursor.execute(safe_sql)
        columns = [desc[0] for desc in cursor.description]
        results = cursor.fetchall()
        cursor.close()
        conn.close()
        return {"type": "sql", "query": safe_sql, "columns": columns, "results": results}

    except SQLValidationError as e:
        cursor.close()
        conn.close()
        return {"type": "error", "message": str(e)}
