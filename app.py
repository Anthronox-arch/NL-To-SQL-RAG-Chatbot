import streamlit as st
import requests
import pandas as pd
import sqlparse

API_URL  = "http://127.0.0.1:8000/ask"

st.title("Retail Sales Analytics - NL to SQL")

question = st.text_input("Ask a question about the data:")


def make_unique_columns(columns):
    seen = {}
    unique = []
    for col in columns:
        if col in seen:
            seen[col] += 1
            unique.append(f"{col}_{seen[col]}")
        else:
            seen[col] = 0
            unique.append(col)

    return unique


if st.button("Ask") and question:
    with st.spinner("Thinking..."):
        try:
            response = requests.post(API_URL, json = {"question": question})
            data = response.json()

        except requests.exceptions.ConnectionError:
            st.error("Could not reach the API.")
            data = None

    if data:
        if data["type"] == "sql":
            formatted_sql = sqlparse.format(data["query"], reindent = True, keyword_case = "upper")
            st.subheader("Generated SQL")
            st.code(formatted_sql, language = "sql")
            st.subheader("Results")
            results = data["results"]
            columns = data["columns"]

            if len(results) == 1 and len(columns) == 1:
                st.metric(label = columns[0], value = str(results[0][0]))

            else:
                columns = make_unique_columns(data["columns"])
                df = pd.DataFrame(results, columns = columns)
                st.dataframe(df, hide_index = True)

        elif data["type"] == "conceptual":
            st.subheader("Answer")
            st.write(data["answer"])

        elif data["type"] == "error":
            st.warning(f"Validation error: {data["message"]}")
