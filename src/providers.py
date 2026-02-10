from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Literal

import requests

ProviderName = Literal["openai", "gemini"]


@dataclass(frozen=True)
class ModelConfig:
    provider: ProviderName
    model: str
    api_key: str
    label: str

    def validate(self) -> None:
        if self.provider not in ("openai", "gemini"):
            raise ValueError(f"Unsupported provider: {self.provider}")
        if not self.model or not self.model.strip():
            raise ValueError("Missing model id.")
        if not self.api_key or not self.api_key.strip():
            raise ValueError("Missing API key.")


def _parse_responses_output(resp) -> str:
    """Backward/forward compatible parsing for OpenAI Responses API outputs."""
    if hasattr(resp, "output_text") and isinstance(getattr(resp, "output_text"), str):
        return resp.output_text.strip()

    out_parts = []
    for item in getattr(resp, "output", []) or []:
        if getattr(item, "type", None) == "message":
            for c in getattr(item, "content", []) or []:
                if getattr(c, "type", None) == "output_text":
                    out_parts.append(getattr(c, "text", ""))
    return "".join(out_parts).strip()


def translate_openai(api_key: str, model: str, system_prompt: str, text: str) -> str:
    """
    Uses OpenAI Chat Completions (works fine).
    """
    from openai import OpenAI

    client = OpenAI(api_key=api_key)

    resp = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": text},
        ],
        temperature=0.2,
    )

    return (resp.choices[0].message.content or "").strip()


def translate_gemini(api_key: str, model: str, system_prompt: str, text: str) -> str:
    """
    Gemini REST call (works on Python 3.8).

    Endpoint:
      POST https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key=...

    Notes:
    - model example: "gemini-1.5-flash" or "gemini-1.5-pro"
    """
    if not api_key or not api_key.strip():
        raise ValueError("Missing GEMINI_API_KEY for Gemini provider.")
    if not model or not model.strip():
        raise ValueError("Missing Gemini model name.")

    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    params = {"key": api_key.strip()}

    payload = {
        "systemInstruction": {
            "parts": [{"text": system_prompt}]
        },
        "contents": [
            {
                "role": "user",
                "parts": [{"text": text}]
            }
        ],
        "generationConfig": {
            "temperature": 0.2,
        },
    }

    r = requests.post(url, params=params, json=payload, timeout=120)
    # print("Gemini called:", model)


    if r.status_code != 200:
        # Make errors super readable in Streamlit
        raise RuntimeError(
            f"Gemini API error {r.status_code}:\n{r.text}"
        )

    data = r.json()

    # Typical response: candidates[0].content.parts[0].text
    try:
        return (data["candidates"][0]["content"]["parts"][0]["text"] or "").strip()
    except Exception:
        raise RuntimeError(
            "Unexpected Gemini response shape:\n"
            + json.dumps(data, ensure_ascii=False, indent=2)[:4000]
        )


def translate_any(cfg: ModelConfig, system_prompt: str, text: str) -> str:
    if cfg.provider == "openai":
        return translate_openai(cfg.api_key, cfg.model, system_prompt, text)
    if cfg.provider == "gemini":
        return translate_gemini(cfg.api_key, cfg.model, system_prompt, text)
    raise ValueError(f"Unknown provider: {cfg.provider}")
