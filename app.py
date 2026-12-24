import streamlit as st
import pandas as pd
import json
from pathlib import Path
from openai import OpenAI

cfg = json.loads(Path(__file__).with_name("project.json").read_text(encoding="utf-8-sig"))

st.set_page_config(page_title=cfg["name"], page_icon="🤖", layout="wide")
st.title("🤖 " + cfg["name"])
st.caption(cfg["tagline"])

if "records" not in st.session_state:
    st.session_state.records = []

st.sidebar.header("AI Provider")
provider = st.sidebar.selectbox("Choose provider", ["Gemini", "Groq", "OpenAI", "OpenRouter", "DeepSeek", "Mistral", "Custom OpenAI-compatible"])
defaults = {
    "Gemini": ("https://generativelanguage.googleapis.com/v1beta/openai/", "gemini-3.5-flash-lite"),
    "Groq": ("https://api.groq.com/openai/v1", "llama-3.3-70b-versatile"),
    "OpenAI": ("https://api.openai.com/v1", "gpt-4o-mini"),
    "OpenRouter": ("https://openrouter.ai/api/v1", "openai/gpt-4o-mini"),
    "DeepSeek": ("https://api.deepseek.com", "deepseek-chat"),
    "Mistral": ("https://api.mistral.ai/v1", "mistral-small-latest"),
    "Custom OpenAI-compatible": ("", "")
}
default_url, default_model = defaults[provider]
base_url = st.sidebar.text_input("API base URL", value=default_url)
model = st.sidebar.text_input("Model name", value=default_model)
api_key = st.sidebar.text_input("Your API key", type="password")
st.sidebar.caption("Your key is used for this session. Never commit it to GitHub.")

def ask_ai(question):
    if not api_key:
        return "Please enter your API key in the sidebar."
    try:
        client = OpenAI(api_key=api_key, base_url=base_url or None)
        response = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": cfg["prompt"]},
                {"role": "user", "content": question}
            ],
            temperature=0.7
        )
        return response.choices[0].message.content or "No response received."
    except Exception as e:
        return f"AI request failed: {e}"

tab1, tab2, tab3, tab4 = st.tabs(["Dashboard", "Workspace", "AI Assistant", "Records"])

with tab1:
    st.subheader("Business Dashboard")
    a, b, c = st.columns(3)
    a.metric("Total records", len(st.session_state.records))
    b.metric("Project", f"#{cfg['id']}")
    c.metric("Status", "Ready")
    if cfg["kind"] == "accountant":
        income = sum(float(r.get("Amount", 0) or 0) for r in st.session_state.records if r.get("Type") == "Income")
        expenses = sum(float(r.get("Amount", 0) or 0) for r in st.session_state.records if r.get("Type") == "Expense")
        x, y, z = st.columns(3)
        x.metric("Income", f"₹{income:,.2f}")
        y.metric("Expenses", f"₹{expenses:,.2f}")
        z.metric("Net balance", f"₹{income-expenses:,.2f}")
    st.info("This is an MVP. Records are stored in the current app session, not a permanent database.")

with tab2:
    st.subheader("Add a new record")
    with st.form("record_form", clear_on_submit=True):
        data = {}
        if cfg["kind"] == "accountant":
            data["Type"] = st.selectbox("Transaction type", ["Income", "Expense"])
        for field in cfg["fields"]:
            if field == "Amount" or field == "Price":
                data[field] = st.number_input(field, min_value=0.0, step=100.0)
            else:
                data[field] = st.text_input(field)
        submitted = st.form_submit_button("Save record")
        if submitted:
            st.session_state.records.append(data)
            st.success("Record saved for this session.")

    st.divider()
    st.subheader("AI content generator")
    task = st.text_area("What should the AI create or help with?")
    if st.button("Generate with AI", key="workspace_ai"):
        if task.strip():
            with st.spinner("Generating..."):
                st.markdown(ask_ai(task))

with tab3:
    st.subheader("Chat with your AI assistant")
    question = st.text_area("Enter your question or task")
    if st.button("Ask AI", type="primary"):
        if question.strip():
            with st.spinner("Thinking..."):
                st.markdown(ask_ai(question))

with tab4:
    st.subheader("Saved session records")
    if st.session_state.records:
        df = pd.DataFrame(st.session_state.records)
        st.dataframe(df, use_container_width=True)
        st.download_button("Download CSV", df.to_csv(index=False).encode("utf-8"), file_name="records.csv", mime="text/csv")
        if st.button("Clear session records"):
            st.session_state.records = []
            st.rerun()
    else:
        st.info("No records saved yet. Add one in Workspace.")

st.divider()
st.caption("AI-generated information may be incorrect. Review important decisions before acting.")
