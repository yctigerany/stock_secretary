import re

import requests

from app.config import OLLAMA_URL, EMBED_MODEL, LLM_MODEL

_THINK = re.compile(r'<think>.*?</think>', re.S)


def embed(texts: list[str]) -> list[list[float]]:
    r = requests.post(f"{OLLAMA_URL}/api/embed",
                      json={"model": EMBED_MODEL, "input": texts}, timeout=120)
    r.raise_for_status()
    return r.json()["embeddings"]


def chat(messages: list[dict], temperature: float = 0.2) -> str:
    r = requests.post(f"{OLLAMA_URL}/api/chat", json={
        "model": LLM_MODEL,
        "messages": messages,
        "stream": False,
        # 8 段 × 800 字的參考資料約 5,000–7,000 tokens，Ollama 預設的 context 太小會被截斷
        "options": {"temperature": temperature, "num_ctx": 16384},
    }, timeout=300)
    r.raise_for_status()
    # 推理型模型(如 Gemma)可能把思考過程放在 <think> 裡，回答前移除
    return _THINK.sub('', r.json()["message"]["content"]).strip()
