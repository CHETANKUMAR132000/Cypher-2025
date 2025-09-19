import os
import sqlite3
import streamlit as st
import requests

from dotenv import load_dotenv
load_dotenv()
# Load API key
GROQ_API_KEY = os.getenv("GROQ_API_KEY")

if not GROQ_API_KEY:
    st.error("❌ Please set your GROQ_API_KEY environment variable.")
    st.stop()

# Groq API endpoint
API_URL = "https://api.groq.com/openai/v1/chat/completions"
MODEL = "openai/gpt-oss-120b"  # can change if needed

def nl_to_sql(question: str, schema: str):
    """Convert natural language question to SQL using Groq API."""
    headers = {"Authorization": f"Bearer {GROQ_API_KEY}"}
    payload = {
        "model": MODEL,
        "messages": [
            {"role": "system", "content": f"You are an expert SQL query generator. "
                                          f"Given a natural language question and a database schema, "
                                          f"return ONLY a valid SQL query and a short explanation.\n\nSchema:\n{schema}"},
            {"role": "user", "content": f"Question: {question}"}
        ],
        "temperature": 0.2,
    }

    response = requests.post(API_URL, headers=headers, json=payload)

    if response.status_code != 200:
        return f"Error: {response.text}", None

    return response.json()["choices"][0]["message"]["content"], None


# Optional: Connect to SQLite DB
def run_query(query):
    try:
        conn = sqlite3.connect("sample.db")
        cur = conn.cursor()
        cur.execute(query)
        rows = cur.fetchall()
        columns = [desc[0] for desc in cur.description] if cur.description else []
        conn.close()
        return rows, columns
    except Exception as e:
        return str(e), []


# Streamlit UI
st.set_page_config(page_title="🔎 Text → SQL Generator", layout="wide")

st.title("🔎 Real-time Text → SQL Generator")
st.write("Enter a natural language question and get the corresponding SQL query using **Groq API**.")

# Database schema for context
schema_text = """
Table: employees
Columns: id (int), name (text), department (text), salary (int), joining_date (date)

Table: departments
Columns: dept_id (int), dept_name (text)
"""

st.subheader("Database Schema")
st.code(schema_text, language="sql")

question = st.text_area("Ask your question in plain English:", height=150)

if st.button("⚡ Generate SQL"):
    if question.strip():
        with st.spinner("Generating SQL query using Groq..."):
            result, _ = nl_to_sql(question, schema_text)

        # Try to split explanation + SQL
        explanation = ""
        sql_query = ""
        if "SELECT" in result.upper():
            parts = result.split("```")
            if len(parts) >= 2:
                sql_query = parts[1].strip()
                explanation = parts[0].strip()
            else:
                sql_query = result.strip()
        else:
            explanation = result

        tab1, tab2, tab3 = st.tabs(["📝 Explanation", "💻 SQL Query", "📊 Run Query (Optional)"])

        with tab1:
            st.markdown(explanation if explanation else "No explanation found.")

        with tab2:
            st.code(sql_query if sql_query else "No SQL query generated.", language="sql")

        with tab3:
            if sql_query:
                rows, cols = run_query(sql_query)
                if isinstance(rows, str):
                    st.error(f"Error running query: {rows}")
                else:
                    st.write("✅ Query Results:")
                    if rows:
                        st.dataframe([dict(zip(cols, row)) for row in rows])
                    else:
                        st.info("No results found.")
    else:
        st.warning("⚠️ Please enter a question first.")
