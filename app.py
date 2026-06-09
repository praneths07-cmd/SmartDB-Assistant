import time

import streamlit as st

from db_interface import get_connector, format_schema, format_relationships
from sql_agent import generate_sql, is_database_question, generate_corrected_sql

st.set_page_config(page_title="Database Chatbot", page_icon="DB", layout="centered")

st.title("Database Chatbot")

# Connect to the database based on static settings in db_interface.py
try:
    connector = get_connector()
    schema = connector.get_schema()
except Exception as e:
    st.error(f"Failed to connect to the database: {e}")
    st.stop()

if "messages" not in st.session_state:
    st.session_state.messages = []

if "debug_details" not in st.session_state:
    st.session_state.debug_details = []


def build_context(limit=10):
    recent_messages = st.session_state.messages[-limit:]
    return "\n".join(
        f"{message['role'].title()}: {message['content']}"
        for message in recent_messages
    )
#------------------Prompting for our rules the Bot Before execution-----------------

def answer_from_result(question, sql_query, result, conversation_context):
    if not result:
        return "No matching information was found."
    prompt = f"""
You are a helpful database assistant.

Conversation Context:
{conversation_context or "No previous context."}

User Question:
{question}

SQL Query:
{sql_query}

Database Result:
{result}

Rules:
1. Answer ONLY the user's question.
2. Give a short answer.
3. Do not explain SQL.
4. Do not explain database results.
5. Do not mention tuples, lists, rows, or records.
6. Maximum 1 sentence.
7. Be direct and professional.
8. If the result is empty, say that no matching information was found.

Examples:

Question: How many employees are there?
Result: [(5,)]
Answer: There are 5 employees in the company.

Question: Who has the highest salary?
Result: [('David', 80000)]
Answer: David has the highest salary, earning Rs. 80,000.

Now answer:
"""

    try:
        import ollama
    except ModuleNotFoundError as exc:
        raise RuntimeError(
            "The ollama Python package is not installed. Run: pip install -r requirements.txt"
        ) from exc

    response = ollama.chat(
        model="qwen2.5:7b",
        messages=[{"role": "user", "content": prompt}]
    )

    return response["message"]["content"].strip()


for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.write(message["content"])

question = st.chat_input("Ask questions about the database...")

if question:
    st.session_state.messages.append({"role": "user", "content": question})

    with st.chat_message("user"):
        st.write(question)

    try:
        connector = get_connector()
        db_type = connector.engine.name
        
        # Select relevant tables to prevent local LLM context flooding and timeouts
        from sql_agent import select_relevant_tables
        all_table_names = list(schema.keys())
        relevant_tables = select_relevant_tables(question, all_table_names, build_context())
        filtered_schema = {t: schema[t] for t in relevant_tables if t in schema}
        schema_text = format_schema(filtered_schema)
        
        # Filter relationships to only include those relevant to the selected tables
        all_relationships = connector.get_relationships()
        filtered_relationships = []
        for rel in all_relationships:
            parts = rel.split("->")
            if len(parts) == 2:
                t1 = parts[0].split(".")[0].strip()
                t2 = parts[1].split(".")[0].strip()
                if t1 in relevant_tables and t2 in relevant_tables:
                    filtered_relationships.append(rel)
                    
        relationship_text = format_relationships(filtered_relationships)
        conversation_context = build_context()

        with st.chat_message("assistant"):
            with st.spinner("Checking database relevance..."):
                if len(question.split()) <= 3:
                    # Expand short-form question for better LLM understanding
                    question = f"Interpret the short query: {question}"
                relevant = is_database_question(
                    question,
                    schema_text,
                    conversation_context
                )

            if not relevant:
                if len(question.split()) <= 3:
                    # Expand short-form question for better LLM understanding
                    question = f"Please clarify: {question}"
                answer = "I cannot answer that because the required information is not available in the database."
                st.write(answer)
                st.session_state.messages.append(
                    {"role": "assistant", "content": answer}
                )
                st.stop()

            start_time = time.perf_counter()

            with st.spinner("Generating SQL..."):
                sql_query = generate_sql(
                    question=question,
                    schema_text=schema_text,
                    relationship_text=relationship_text,
                    conversation_context=conversation_context
                )

            #-------------------Executing the generated SQL Queries with self-correction-----------------
            max_retries = 2
            retry_count = 0
            result = None
            sql_error = None

            while retry_count <= max_retries:
                try:
                    spinner_text = "Querying database..." if retry_count == 0 else f"Retrying query (attempt {retry_count}/{max_retries})..."
                    with st.spinner(spinner_text):
                        result = connector.execute_query(sql_query)
                        sql_error = None
                        break
                except Exception as e:
                    sql_error = str(e)
                    retry_count += 1
                    if retry_count <= max_retries:
                        with st.spinner(f"Self-correcting SQL (attempt {retry_count}/{max_retries})..."):
                            try:
                                sql_query = generate_corrected_sql(
                                    question=question,
                                    schema_text=schema_text,
                                    relationship_text=relationship_text,
                                    failed_sql=sql_query,
                                    error_message=sql_error,
                                    conversation_context=conversation_context
                                )
                            except Exception as correction_err:
                                sql_error = f"SQL correction failed: {correction_err}"
                                break
                    else:
                        break

            if sql_error:
                answer = f"I generated an invalid database query: `{sql_query}`. Error: {sql_error}. Please try rephrasing your question."
                st.write(answer)
                st.session_state.messages.append(
                    {"role": "assistant", "content": answer}
                )
                st.stop()

            execution_time = time.perf_counter() - start_time

            #-------------------Generating the final answer from the SQL result----------------

            with st.spinner("Generating answer..."):
                answer = answer_from_result(
                    question,
                    sql_query,
                    result,
                    conversation_context
                )

            st.write(answer)
            st.session_state.messages.append(
                {"role": "assistant", "content": answer}
            )
            st.session_state.debug_details.append(
                {
                    "question": question,
                    "sql": sql_query,
                    "result": result,
                    "execution_time": execution_time,
                }
            )

        latest_debug = st.session_state.debug_details[-1]
        with st.expander("Technical Details", expanded=False):
            st.subheader("Generated SQL")
            st.code(latest_debug["sql"])

            st.subheader("Database Result")
            st.write(latest_debug["result"])

            st.subheader("Execution Time")
            st.write(f"{latest_debug['execution_time']:.3f} seconds")

    except Exception as e:
        error_message = f"Sorry, I could not complete that request. {e}"
        st.chat_message("assistant").write(error_message)
        st.session_state.messages.append(
            {"role": "assistant", "content": error_message}
        )
