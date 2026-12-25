import streamlit as st
import requests

PROVIDERS = {
    "OpenAI": ("https://api.openai.com/v1", "gpt-4o-mini"),
    "Groq": ("https://api.groq.com/openai/v1", "llama-3.3-70b-versatile"),
    "OpenRouter": ("https://openrouter.ai/api/v1", "openai/gpt-4o-mini"),
    "Mistral": ("https://api.mistral.ai/v1", "mistral-small-latest"),
    "DeepSeek": ("https://api.deepseek.com", "deepseek-chat"),
    "Custom / Qwen": ("", ""),
    "Gemini": ("https://generativelanguage.googleapis.com/v1beta", "gemini-2.5-flash"),
    "Anthropic Claude": ("https://api.anthropic.com/v1", "claude-3-5-haiku-latest"),
}

def render_ai_settings():
    st.sidebar.subheader("Universal AI Engine")
    provider = st.sidebar.selectbox("AI Provider", list(PROVIDERS))
    default_url, default_model = PROVIDERS[provider]
    base_url = st.sidebar.text_input("API Base URL", value=default_url)
    model = st.sidebar.text_input("Model Name", value=default_model)
    api_key = st.sidebar.text_input("API Key", type="password")
    return {
        "provider": provider,
        "base_url": base_url.strip().rstrip("/"),
        "model": model.strip(),
        "api_key": api_key.strip()
    }

def generate_response(prompt, settings, system_prompt="You are a helpful assistant."):
    provider = settings["provider"]
    key = settings["api_key"]
    model = settings["model"]
    base = settings["base_url"]

    if not key:
        raise ValueError("Please enter your API key in the sidebar.")
    if not model:
        raise ValueError("Please enter a model name.")

    if provider == "Gemini":
        url = f"{base}/models/{model}:generateContent?key={key}"
        body = {
            "systemInstruction": {"parts": [{"text": system_prompt}]},
            "contents": [{"parts": [{"text": prompt}]}]
        }
        response = requests.post(url, json=body, timeout=120)
        response.raise_for_status()
        return response.json()["candidates"][0]["content"]["parts"][0]["text"]

    if provider == "Anthropic Claude":
        response = requests.post(
            f"{base}/messages",
            headers={
                "x-api-key": key,
                "anthropic-version": "2023-06-01",
                "content-type": "application/json"
            },
            json={
                "model": model,
                "max_tokens": 2048,
                "system": system_prompt,
                "messages": [{"role": "user", "content": prompt}]
            },
            timeout=120
        )
        response.raise_for_status()
        return "".join(
            part.get("text", "") for part in response.json()["content"]
            if part.get("type") == "text"
        )

    response = requests.post(
        f"{base}/chat/completions",
        headers={"Authorization": f"Bearer {key}"},
        json={
            "model": model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": prompt}
            ],
            "temperature": 0.7
        },
        timeout=120
    )
    response.raise_for_status()
    return response.json()["choices"][0]["message"]["content"]
