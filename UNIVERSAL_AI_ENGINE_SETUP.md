# Universal AI Engine

Provider-independent AI connector added to this project.

Providers: OpenAI, Groq, Gemini, Anthropic Claude, OpenRouter, Mistral, DeepSeek and custom OpenAI-compatible endpoints.

To connect it inside app.py:

```python
from universal_ai_engine import render_ai_settings, generate_response
ai_settings = render_ai_settings()
answer = generate_response('Your prompt here', ai_settings)
```

Enter API keys in the sidebar. Never commit API keys to GitHub.
For your own Qwen model, provide its OpenAI-compatible API endpoint under Custom / Qwen.
