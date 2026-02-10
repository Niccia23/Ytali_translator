from __future__ import annotations

from typing import Dict, List, Tuple, Optional

from .providers import ModelConfig, translate_any
from .text_utils import join_parts
from .prompts import LITERAL_PROMPT, NEUTRAL_PROMPT


def _runtime_badge(cfg: ModelConfig) -> str:
    # Example: "A | openai | gpt-4.1-mini"
    return f"{cfg.label.split(':', 1)[0]} | {cfg.provider} | {cfg.model}"


def run_translation_for_model(
    cfg: ModelConfig,
    chunks: List[str],
    progress,
    progress_prefix: str = "",
) -> Tuple[str, str]:
    literal_parts: List[str] = []
    neutral_parts: List[str] = []

    n = max(len(chunks), 1)
    badge = _runtime_badge(cfg)

    for i, c in enumerate(chunks, start=1):
        progress.progress(
            int((i - 1) / n * 100),
            text=f"{progress_prefix} {badge} — chunk {i}/{n} (literal)…",
        )
        literal_parts.append(translate_any(cfg, LITERAL_PROMPT, c))

        progress.progress(
            int((i - 1) / n * 100),
            text=f"{progress_prefix} {badge} — chunk {i}/{n} (neutral)…",
        )
        neutral_parts.append(translate_any(cfg, NEUTRAL_PROMPT, c))

    progress.progress(100, text=f"{progress_prefix} {badge} — done.")
    return join_parts(literal_parts), join_parts(neutral_parts)


def run_translation_two_models(
    cfg_a: ModelConfig,
    cfg_b: ModelConfig,
    chunks: List[str],
    progress,
    compare_first_n_chunks: Optional[int] = None,
) -> Dict[str, Dict[str, str]]:
    """
    Returns:
      {
        "<label>": {
          "literal": "...",
          "neutral": "...",
          "_runtime": {"provider": "...", "model": "...", "label": "..."}
        },
        ...
      }
    """
    results: Dict[str, Dict[str, str]] = {}

    work_chunks = chunks
    if compare_first_n_chunks and compare_first_n_chunks > 0:
        work_chunks = chunks[:compare_first_n_chunks]

    a_lit, a_neu = run_translation_for_model(cfg_a, work_chunks, progress, progress_prefix="1/2")
    results[cfg_a.label] = {
        "literal": a_lit,
        "neutral": a_neu,
        "_runtime": {"provider": cfg_a.provider, "model": cfg_a.model, "label": cfg_a.label},
    }

    b_lit, b_neu = run_translation_for_model(cfg_b, work_chunks, progress, progress_prefix="2/2")
    results[cfg_b.label] = {
        "literal": b_lit,
        "neutral": b_neu,
        "_runtime": {"provider": cfg_b.provider, "model": cfg_b.model, "label": cfg_b.label},
    }

    return results
