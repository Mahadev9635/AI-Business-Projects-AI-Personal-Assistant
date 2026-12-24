import streamlit as st
import pandas as pd
import sqlite3
import io
from datetime import date
from openai import OpenAI

st.set_page_config(page_title="My AI Personal Assistant", page_icon="🤖", layout="wide")

DB = "assistant.db"

def db():
    return sqlite3.connect(DB, check_same_thread=False)

def setup():
    with db() as con:
        con.execute("""CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT, priority TEXT, due_date TEXT,
            completed INTEGER DEFAULT 0)""")
        con.execute("""CREATE TABLE IF NOT EXISTS notes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT, content TEXT, created TEXT)""")
        con.execute("""CREATE TABLE IF NOT EXISTS routines (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT, time TEXT, completed INTEGER DEFAULT 0)""")

setup()

st.title("🤖 My AI Personal Assistant")
st.caption("Your AI-powered workspace for productivity, planning and everyday tasks.")

st.sidebar.title("⚙️ AI Settings")
provider = st.sidebar.selectbox("AI Provider", [
    "Gemini", "Groq", "OpenAI", "OpenRouter",
    "DeepSeek", "Mistral", "Custom OpenAI-compatible"
])

defaults = {
    "Gemini": ("https://generativelanguage.googleapis.com/v1beta/openai/", "gemini-3.5-flash-lite"),
    "Groq": ("https://api.groq.com/openai/v1", "llama-3.3-70b-versatile"),
    "OpenAI": ("https://api.openai.com/v1", "gpt-4o-mini"),
    "OpenRouter": ("https://openrouter.ai/api/v1", "openai/gpt-4o-mini"),
    "DeepSeek": ("https://api.deepseek.com", "deepseek-chat"),
    "Mistral": ("https://api.mistral.ai/v1", "mistral-small-latest"),
    "Custom OpenAI-compatible": ("", "")
}

base_default, model_default = defaults[provider]
base_url = st.sidebar.text_input("API Base URL", value=base_default)
model = st.sidebar.text_input("Model name", value=model_default)
api_key = st.sidebar.text_input("Your API key", type="password")
st.sidebar.caption("API key is kept in this session only. Never share or commit it.")

def ask_ai(prompt, system="You are a helpful personal AI assistant. Reply clearly and practically."):
    if not api_key:
        return "Please enter your API key in the sidebar first."
    if not model.strip():
        return "Please enter a model name."
    try:
        client = OpenAI(api_key=api_key, base_url=base_url.strip() or None)
        result = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": prompt}
            ],
            temperature=0.7
        )
        return result.choices[0].message.content or "No response received."
    except Exception as e:
        return f"AI request failed: {e}"

def rows(query, params=()):
    with db() as con:
        return pd.read_sql_query(query, con, params=params)

def execute(query, params=()):
    with db() as con:
        con.execute(query, params)

tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
    "🏠 Dashboard", "💬 AI Chat", "✅ Tasks",
    "📝 Notes", "📅 Daily Routine", "📄 Documents"
])

with tab1:
    tasks = rows("SELECT * FROM tasks")
    notes = rows("SELECT * FROM notes")
    routines = rows("SELECT * FROM routines")
    a, b, c, d = st.columns(4)
    a.metric("Total Tasks", len(tasks))
    b.metric("Completed Tasks", int(tasks["completed"].sum()) if not tasks.empty else 0)
    c.metric("Saved Notes", len(notes))
    d.metric("Daily Activities", len(routines))
    st.subheader("Your Productivity Overview")
    if not tasks.empty:
        st.write("**Pending Tasks**")
        st.dataframe(tasks[tasks["completed"] == 0], use_container_width=True, hide_index=True)
    else:
        st.info("No tasks yet. Add your first task in the Tasks tab.")
    st.caption("Your notes, tasks and routines are stored in a local SQLite database. Streamlit Cloud local storage may reset when the app restarts.")

with tab2:
    st.subheader("Chat with your AI")
    if "chat_history" not in st.session_state:
        st.session_state.chat_history = []
    for item in st.session_state.chat_history:
        with st.chat_message(item["role"]):
            st.markdown(item["content"])
    question = st.chat_input("Ask anything or tell your AI what to do...")
    if question:
        st.session_state.chat_history.append({"role": "user", "content": question})
        with st.chat_message("user"):
            st.markdown(question)
        with st.chat_message("assistant"):
            with st.spinner("Thinking..."):
                answer = ask_ai(question)
                st.markdown(answer)
        st.session_state.chat_history.append({"role": "assistant", "content": answer})
    if st.button("Clear chat history"):
        st.session_state.chat_history = []
        st.rerun()

with tab3:
    st.subheader("Task Manager")
    with st.form("new_task", clear_on_submit=True):
        title = st.text_input("Task title")
        priority = st.selectbox("Priority", ["High", "Medium", "Low"])
        due = st.date_input("Due date", value=date.today())
        if st.form_submit_button("Add Task"):
            if title.strip():
                execute("INSERT INTO tasks(title,priority,due_date) VALUES(?,?,?)",
                        (title.strip(), priority, str(due)))
                st.success("Task added!")
                st.rerun()
            else:
                st.warning("Enter a task title.")
    tasks = rows("SELECT * FROM tasks ORDER BY completed, due_date")
    if not tasks.empty:
        st.dataframe(tasks, use_container_width=True, hide_index=True)
        task_ids = tasks["id"].tolist()
        selected = st.selectbox("Select task", task_ids, format_func=lambda x: str(tasks.loc[tasks.id == x, "title"].iloc[0]))
        x, y = st.columns(2)
        if x.button("Mark Complete"):
            execute("UPDATE tasks SET completed=1 WHERE id=?", (int(selected),))
            st.rerun()
        if y.button("Delete Task"):
            execute("DELETE FROM tasks WHERE id=?", (int(selected),))
            st.rerun()
        st.download_button("Export Tasks CSV", tasks.to_csv(index=False).encode("utf-8"), "tasks.csv", "text/csv")

with tab4:
    st.subheader("Personal Notes")
    with st.form("new_note", clear_on_submit=True):
        note_title = st.text_input("Note title")
        content = st.text_area("Write your note", height=150)
        if st.form_submit_button("Save Note"):
            if note_title.strip() and content.strip():
                execute("INSERT INTO notes(title,content,created) VALUES(?,?,?)",
                        (note_title.strip(), content.strip(), str(date.today())))
                st.success("Note saved!")
                st.rerun()
            else:
                st.warning("Enter a title and note.")
    all_notes = rows("SELECT * FROM notes ORDER BY id DESC")
    if not all_notes.empty:
        for _, note in all_notes.iterrows():
            with st.expander(note["title"]):
                st.write(note["content"])
                st.caption("Created: " + note["created"])
                if st.button("Delete this note", key=f"note_{note['id']}"):
                    execute("DELETE FROM notes WHERE id=?", (int(note["id"]),))
                    st.rerun()
        st.download_button("Export Notes CSV", all_notes.to_csv(index=False).encode("utf-8"), "notes.csv", "text/csv")

with tab5:
    st.subheader("Daily Routine Planner")
    with st.form("new_routine", clear_on_submit=True):
        activity = st.text_input("Activity")
        routine_time = st.time_input("Time")
        if st.form_submit_button("Add Activity"):
            if activity.strip():
                execute("INSERT INTO routines(title,time) VALUES(?,?)",
                        (activity.strip(), str(routine_time)))
                st.success("Activity added!")
                st.rerun()
            else:
                st.warning("Enter an activity.")
    routine_data = rows("SELECT * FROM routines ORDER BY time")
    if not routine_data.empty:
        for _, item in routine_data.iterrows():
            x, y = st.columns([4, 1])
            x.write(("✅ " if item["completed"] else "⬜ ") + item["time"] + " — " + item["title"])
            if not item["completed"] and y.button("Done", key=f"routine_{item['id']}"):
                execute("UPDATE routines SET completed=1 WHERE id=?", (int(item["id"]),))
                st.rerun()
        if st.button("Reset today's routine"):
            execute("UPDATE routines SET completed=0")
            st.rerun()

with tab6:
    st.subheader("AI Document Assistant")
    uploaded = st.file_uploader("Upload TXT, MD or PDF", type=["txt", "md", "pdf"])
    if uploaded:
        try:
            if uploaded.name.lower().endswith(".pdf"):
                from pypdf import PdfReader
                reader = PdfReader(uploaded)
                document_text = "\n".join(page.extract_text() or "" for page in reader.pages)
            else:
                document_text = uploaded.getvalue().decode("utf-8", errors="replace")
            st.success(f"Loaded: {uploaded.name}")
            st.text_area("Document preview", document_text, height=180)
            action = st.selectbox("What should AI do?", [
                "Summarize this document",
                "Explain it in simple language",
                "Extract important points",
                "Create questions and answers",
                "Ask a custom question"
            ])
            custom = st.text_input("Custom question (optional)")
            if st.button("Analyze Document", type="primary"):
                prompt = f"Document:\n{document_text[:25000]}\n\nTask: {action}\nQuestion: {custom}"
                with st.spinner("Analyzing document..."):
                    st.markdown(ask_ai(prompt, "You are an expert document assistant. Be accurate and do not invent details."))
        except Exception as e:
            st.error(f"Could not read document: {e}")
    st.caption("Scanned PDFs without selectable text may not extract correctly.")

st.divider()
st.caption("My AI Personal Assistant | Built with Streamlit and Python")
