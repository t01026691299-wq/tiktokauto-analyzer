"""Cloud Gemini Video Analyzer (sticky fast Flash-Lite models + full 15-image Viral Roblox rubric)."""

from __future__ import annotations

import json
import os
import re
import threading
import time
from pathlib import Path
from typing import Any

from google import genai
from google.genai import types

from worker.media_extract import build_analysis_proxy
from worker.schema import BANNED_CHARACTER_SHORTHANDS, VideoAnalysisResult

MODEL_FALLBACK_CHAIN = [
    "gemini-3.1-flash-lite",
    "gemini-3.5-flash-lite",
    "gemini-3.5-flash",
]

_MODEL_LOCK = threading.Lock()
_LAST_WORKING_MODEL = ""

RUBRIC_PROMPT = """
Du bist ein Elite-Roblox-Story-Analyst, Viral-Content-Stratege und Video-Prompt-Architekt.
Analysiere das hochgeladene Video (BILD UND TON vollständig auswerten!) extrem gründlich und präzise.

Bewerte streng nach ALLEN Kriterien aus dem 15-Bilder-Regelwerk PLUS technischen & kreativen Videodaten:
1. Content-Regeln & Prioritäts-Kategorien (Family-friendly, Kid-safe, Advertiser-friendly, Original, Emotionally engaging, Watch-time/Retention; Kategorien: Roblox Rich vs Poor Stories, Roblox Mystery Stories, Roblox Secret Wealth Stories, Roblox Family Stories, Roblox Funny Stories, Roblox Cartoon Adventure Stories, Other) + story_title_guess + one_line_story_description.
2. VISUAL STYLE LOCK: 8 Pflichtpunkte (Roblox 3D, Bright colorful, Soft cinematic lighting, Soft shadows, High-quality rendering, Cartoon visuals, Family-friendly, Roblox avatars only) + 4 Verbote (Realistic humans, Celebrity likenesses, Live-action visuals, Graphic content).
3. CHARACTER CONSISTENCY: Alle Hauptfiguren mit allen 9 Merkmalen (Hair style/color, Eye color, Face/Expression style, Clothing colors, Shoes, Accessories, Body proportions) + komplettes full_appearance_prompt OHNE verbotene Abkürzungen ("same character", "same appearance", "same outfit", "same boy", "same girl").
4. WORLD CONSISTENCY: 1 Roblox-Welt, Environment style, Lighting, Atmosphere, Color palette, Camera/Rendering quality, Continuous movie feel, Schauplätze, Weitwinkel, Texturen, Wetter/Partikel.
5. FLOW CONTINUITY (Google Flow): Nahtlose Übergänge, 1-2s Anschluss, keine plötzlichen Ortswechsel/Resets, starke End-Frames.
6. SCENE RULES & HOOK: 0-2s Neugier ("What happened?" / "What's going to happen next?"), kein langsames Intro, 9x8s-Passung, Untertitel-Stil, Szenen-Liste (max. 12 wichtigste Szenen mit allen Feldern & Mini-Cliffhanger).
7. VISUAL STORYTELLING & DIALOGUE: Visuelle Momente vor langen Gesprächen; Dialog-Check (nur Charaktere, Simple American English, kurze Sätze, NO narrator, NO voice-over). Bei deutschen #indieserstadt-Videos getrennt bewerten: overall_15img_rubric_score (streng 15-Bilder) vs. niche_virality_score (reale TikTok/Shorts-Stärke).
8. RETENTION BOOST (8 Trigger: Surprise, Mystery, Discovery, Emotional moment, Wealth upgrade, Secret reveal, Unexpected problem, Unexpected opportunity) + Payoff-Ending.
9. YOUTUBE OPTIMIZATION (alle 11 Faktoren) + Binge-Worthy Score.
10. FARBEN, BILDER, MUSIK, SFX & ANIMATION: Farb-/Licht-/Bloom-Stimmung, Musik nach Akt + Wechsel-Timestamps, SFX-Liste mit Timestamps, Stimme/Pacing, Animation/Rig + Audio-Sync, Kamera-Stil.

Antworte für Beschreibungen, Stärken, Lücken und Tipps klar auf Deutsch (Transkript in Originalsprache, full_appearance_prompt in Englisch).
""".strip()


def _candidates(preferred_model: str = "") -> list[str]:
    pref = (preferred_model or os.environ.get("GEMINI_MODEL", "gemini-3.1-flash-lite")).strip()
    with _MODEL_LOCK:
        sticky = _LAST_WORKING_MODEL
    seen: set[str] = set()
    out: list[str] = []
    for m in [sticky, pref] + MODEL_FALLBACK_CHAIN:
        if m and m not in seen:
            seen.add(m)
            out.append(m)
    return out


def _sanitize(result: dict[str, Any]) -> dict[str, Any]:
    for ch in result.get("character_consistency", {}).get("characters", []):
        p = str(ch.get("full_appearance_prompt") or "")
        for banned in BANNED_CHARACTER_SHORTHANDS:
            if banned in p.lower():
                p = re.sub(re.escape(banned), "this Roblox avatar", p, flags=re.IGNORECASE)
        ch["full_appearance_prompt"] = p
    return result


def analyze_video_with_gemini(
    *,
    video_path: Path,
    out_dir: Path,
    source_meta: dict[str, Any],
    media_metrics: dict[str, Any],
    preferred_model: str = "gemini-3.1-flash-lite",
) -> tuple[dict[str, Any], str]:
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY fehlt.")

    client = genai.Client(api_key=api_key, http_options=types.HttpOptions(timeout=55_000))
    upload_path = build_analysis_proxy(video_path, out_dir, duration_sec=float(media_metrics.get("duration_sec") or 0.0))

    ctx = {
        "platform": source_meta.get("platform", "tiktok"),
        "author": source_meta.get("author", ""),
        "title": source_meta.get("title", ""),
        "caption": str(source_meta.get("caption", ""))[:400],
        "hashtags": source_meta.get("hashtags", []),
        "views": source_meta.get("views", 0),
        "likes": source_meta.get("likes", 0),
        "comments": source_meta.get("comments", 0),
        "shares": source_meta.get("shares", 0),
        "measured_duration_sec": media_metrics.get("duration_sec", 0.0),
        "measured_fps": media_metrics.get("fps", 0.0),
        "measured_cuts_per_minute": media_metrics.get("cuts_per_minute", 0.0),
        "measured_dominant_colors_hex": media_metrics.get("dominant_colors_hex", []),
        "measured_mean_volume_db": media_metrics.get("mean_volume_db"),
    }
    prompt = f"{RUBRIC_PROMPT}\n\nZusatzdaten:\n{json.dumps(ctx, ensure_ascii=False, indent=2)}"

    uploaded = client.files.upload(file=str(upload_path))
    try:
        deadline = time.time() + 150
        while True:
            st = str(getattr(uploaded, "state", "") or "").upper()
            if "ACTIVE" in st:
                break
            if "FAILED" in st:
                raise RuntimeError(f"Gemini File processing failed: {st}")
            if time.time() > deadline:
                raise TimeoutError("Gemini Files API Timeout.")
            time.sleep(1.2)
            uploaded = client.files.get(name=uploaded.name)

        last_err: Exception | None = None
        for sweep in range(2):
            for model_name in _candidates(preferred_model):
                try:
                    print(f"    -> Gemini ({model_name})...", flush=True)
                    resp = client.models.generate_content(
                        model=model_name,
                        contents=[uploaded, prompt],
                        config=types.GenerateContentConfig(
                            response_mime_type="application/json",
                            response_schema=VideoAnalysisResult,
                            temperature=0.2,
                        ),
                    )
                    raw = re.sub(r"^```(?:json)?\s*|\s*```$", "", (resp.text or "").strip())
                    parsed = VideoAnalysisResult.model_validate_json(raw).model_dump()
                    with _MODEL_LOCK:
                        global _LAST_WORKING_MODEL
                        _LAST_WORKING_MODEL = model_name
                    return _sanitize(parsed), model_name
                except Exception as exc:
                    last_err = exc
                    print(f"    -> {model_name} Skip: {str(exc)[:110]}", flush=True)
                    time.sleep(0.5)
            if sweep == 0:
                time.sleep(3.0)
        raise RuntimeError(f"Alle Gemini-Modelle fehlgeschlagen: {last_err}")
    finally:
        try:
            client.files.delete(name=uploaded.name)
        except Exception:
            pass
