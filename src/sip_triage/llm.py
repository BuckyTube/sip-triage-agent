"""Pick the chat model from environment settings (.env).

LLM_PROVIDER=ollama     -> a local model through Ollama (default, free, no key)
LLM_PROVIDER=anthropic  -> Claude through the Anthropic API (needs ANTHROPIC_API_KEY)

Both come back as LangChain chat models with the same .invoke() interface,
so the graph does not care which one it gets.
"""

import os

from dotenv import load_dotenv

REQUEST_TIMEOUT_S = 120  # one model call may not take longer than this


def make_llm():
    load_dotenv()
    provider = os.getenv("LLM_PROVIDER", "ollama").strip().lower()

    if provider == "ollama":
        from langchain_ollama import ChatOllama

        return ChatOllama(
            model=os.getenv("LLM_MODEL", "qwen2.5:3b"),
            base_url=os.getenv("OLLAMA_BASE_URL", "http://localhost:11434"),
            temperature=0,  # same trace -> (nearly) the same answer
            num_predict=400,  # cap the answer length
            client_kwargs={"timeout": REQUEST_TIMEOUT_S},
        )

    if provider == "anthropic":
        from langchain_anthropic import ChatAnthropic

        return ChatAnthropic(
            model=os.getenv("LLM_MODEL", "claude-opus-5-5"),
            max_tokens=4000,  # room for the model's own thinking plus a short answer
            default_request_timeout=REQUEST_TIMEOUT_S,
            max_retries=0,  # retries are done once, by the graph's RetryPolicy
        )

    raise ValueError(f"Unknown LLM_PROVIDER {provider!r}: use 'ollama' or 'anthropic'")


def describe_llm(llm) -> str:
    if llm is None:
        return "none (--no-llm)"
    name = getattr(llm, "model", None) or getattr(llm, "model_name", None) or "?"
    return f"{type(llm).__name__} / {name}"
