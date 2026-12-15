"""
server/core/director_engine.py

v3.0 Semantic Director Engine:
- Removes dead air via waveform silence detection
- Uses LLM Semantic Beat Detection (via ModelGateway) to locate emotional peaks,
  shocking stats, punchlines, and topic transitions—replacing rigid keyword matching
- Applies hardware-accelerated FFmpeg punch-in zoom ramps, SFX hits, and EBU R128 loudness mastering
"""

import logging
from typing import List, Dict, Any

from server.core.model_gateway import gateway


def detect_semantic_beats(segments: List[Dict[str, Any]], max_beats: int = 12) -> List[Dict[str, Any]]:
    """
    Uses ModelGateway to identify high-impact semantic moments (hooks, stats, reveals,
    emotional peaks, topic shifts) from timestamped transcript segments.
    Falls back gracefully to energy/keyword heuristics if no LLM provider is configured.
    """
    lines = []
    for seg in segments or []:
        st = float(seg.get("start", 0.0))
        en = float(seg.get("end", st + 1.0))
        txt = str(seg.get("text", "")).strip()
        if txt:
            lines.append(f"[{st:.1f}-{en:.1f}] {txt}")

    if not lines:
        return []

    transcript_block = "\n".join(lines[:120])
    prompt = f"""You are an elite Facebook wildlife-education retention editor. Focus on evidence-led pacing, clear animal behaviour, and accessible explanations.
Identify up to {max_beats} exact timestamps where a subtle camera punch-in zoom or SFX accent maximizes viewer retention
(e.g., surprising numbers, bold claims, emotional reveals, topic pivots, punchlines).
Space beats at least 4 seconds apart so edits feel intentional, not chaotic.

Return JSON ONLY:
{{
  "beats": [
    {{
      "timestamp": float,
      "duration": float (1.2 to 2.5),
      "beat_type": "hook | reveal | stat | punchline | pivot",
      "zoom_scale": float (1.10 to 1.20),
      "sfx": "whoosh | pop | riser | none",
      "reason": "short 5-word reason"
    }}
  ]
}}

TRANSCRIPT:
{transcript_block}"""

    try:
        data = gateway.generate_json(prompt, system_prompt="You are a precision retention editor.", task="director")
        raw_beats = data.get("beats", []) if isinstance(data, dict) else (data if isinstance(data, list) else [])
        cleaned: List[Dict[str, Any]] = []
        last_ts = -10.0
        for b in sorted(raw_beats, key=lambda x: float(x.get("timestamp", 0))):
            ts = float(b.get("timestamp", 0))
            if ts - last_ts < 3.5:
                continue
            cleaned.append({
                "timestamp": max(0.0, ts),
                "duration": max(1.0, min(3.0, float(b.get("duration", 1.6)))),
                "beat_type": str(b.get("beat_type", "reveal")),
                "zoom_scale": max(1.08, min(1.25, float(b.get("zoom_scale", 1.15)))),
                "sfx": str(b.get("sfx", "whoosh")),
                "reason": str(b.get("reason", "Semantic emphasis")),
            })
            last_ts = ts
            if len(cleaned) >= max_beats:
                break
        if cleaned:
            return cleaned
    except Exception as e:
        logging.warning(f"[DirectorEngine] Semantic beat LLM fallback: {e}")

    # Deterministic fallback: detect numeric stats, questions, or emphasis words
    fallback_triggers = {"million", "billion", "percent", "secret", "truth", "never", "actually", "mistake", "warning", "breakthrough"}
    beats: List[Dict[str, Any]] = []
    last_ts = -10.0
    for seg in segments or []:
        for w_info in seg.get("words", []) or []:
            raw_word = str(w_info.get("word", "")).strip()
            clean_word = "".join(c for c in raw_word.lower() if c.isalnum())
            ts = float(w_info.get("start", 0.0))
            is_stat = any(ch.isdigit() for ch in raw_word)
            if (is_stat or clean_word in fallback_triggers) and (ts - last_ts >= 4.0):
                beats.append({
                    "timestamp": max(0.0, ts - 0.15),
                    "duration": 1.5,
                    "beat_type": "stat" if is_stat else "reveal",
                    "zoom_scale": 1.15,
                    "sfx": "whoosh",
                    "reason": f"Emphasis on '{raw_word}'",
                })
                last_ts = ts
                if len(beats) >= max_beats:
                    return beats
    return beats


