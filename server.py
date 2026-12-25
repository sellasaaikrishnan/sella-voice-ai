"""
Sella Voice AI — Backend Server
Converts Tamil, English, and mixed Tamil+English passages into natural,
downloadable MP3 audio using Microsoft Edge Neural TTS (with gTTS fallback).
"""

from __future__ import annotations

import asyncio
import hashlib
import io
import os
import re
import time
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import quote

import edge_tts
import httpx
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from gtts import gTTS
from pydantic import BaseModel, Field

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"
AUDIO_DIR = BASE_DIR / "generated_audio"
AUDIO_DIR.mkdir(parents=True, exist_ok=True)

MAX_TEXT_LENGTH = 5000

app = FastAPI(
    title="Sella Voice AI",
    description="Tamil, English & Mixed Bilingual Text-to-Speech API with Custom Clone Support",
    version="1.3.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Custom Cloned Voice: "Anand" (real voice cloning via ElevenLabs Multilingual v2 OR IndicF5 GPU API)
CUSTOM_CLONE_VOICE_ID = "custom-anand"


def get_anand_backend_status() -> Dict[str, Any]:
    """Detect whether a real cloning backend is configured for Anand."""
    has_elevenlabs = bool(
        os.environ.get("ELEVENLABS_API_KEY", "").strip()
        and os.environ.get("ANAND_VOICE_ID", "").strip()
    )
    has_indicf5 = bool(os.environ.get("ANAND_INDICF5_URL", "").strip())
    if has_elevenlabs:
        return {
            "ready": True,
            "mode": "elevenlabs",
            "label": "ElevenLabs Clone Live",
        }
    if has_indicf5:
        return {
            "ready": True,
            "mode": "indicf5",
            "label": "IndicF5 GPU Clone Live",
        }
    return {
        "ready": False,
        "mode": "setup_required",
        "label": "Setup Needed",
    }


def build_anand_voice_entry() -> Dict[str, Any]:
    status = get_anand_backend_status()
    return {
        "id": CUSTOM_CLONE_VOICE_ID,
        "name": "Anand",
        "language": "mix",
        "locale": "ta-en-IN",
        "region": "Custom Clone",
        "gender": "Male",
        "bold": True,
        "cloned": True,
        "clone_ready": status["ready"],
        "clone_mode": status["mode"],
        "style": status["label"] if status["ready"] else "Exact Clone • TA+EN (Setup Required)",
        "sample": "நண்பர்களே அனைவருக்கும் மாலை வணக்கம்! Welcome to Sella Voice AI.",
    }


# Bold Bilingual Studio Profiles — seamlessly pair deep Tamil & bold English male voices
BILINGUAL_VOICES: List[Dict[str, Any]] = [
    {
        "id": "bilingual-vikram",
        "name": "Vikram",
        "language": "mix",
        "locale": "ta-en-IN",
        "region": "India • Mix",
        "gender": "Male",
        "bold": True,
        "style": "Bold Bilingual Narrator",
        "ta_voice": "ta-IN-ValluvarNeural",
        "en_voice": "en-IN-PrabhatNeural",
        "default_pitch": -6,
        "default_rate": -4,
        "sample": "வணக்கம்! Welcome to Sella Voice AI. Tamil மற்றும் English வார்த்தைகளை தெளிவாகப் படிக்கிறேன்.",
    },
    {
        "id": "bilingual-arjun",
        "name": "Arjun",
        "language": "mix",
        "locale": "ta-en-US",
        "region": "Deep Bass • Mix",
        "gender": "Male",
        "bold": True,
        "style": "Deep Cinematic Male",
        "ta_voice": "ta-IN-ValluvarNeural",
        "en_voice": "en-US-ChristopherNeural",
        "default_pitch": -12,
        "default_rate": -6,
        "sample": "இன்று நாம் Artificial Intelligence மற்றும் தமிழ் தொழில்நுட்பம் பற்றிப் பேசப்போகிறோம்.",
    },
    {
        "id": "bilingual-karthik",
        "name": "Karthik",
        "language": "mix",
        "locale": "ta-en-GB",
        "region": "Broadcast • Mix",
        "gender": "Male",
        "bold": True,
        "style": "Authoritative News Anchor",
        "ta_voice": "ta-MY-SuryaNeural",
        "en_voice": "en-GB-OliverNeural",
        "default_pitch": -5,
        "default_rate": 0,
        "sample": "Breaking News! இன்று சென்னையில் புதிய Digital Summit சிறப்பாக நடைபெறுகிறது.",
    },
    {
        "id": "bilingual-surya-deep",
        "name": "Surya Deep",
        "language": "mix",
        "locale": "ta-en-SG",
        "region": "Power Tone • Mix",
        "gender": "Male",
        "bold": True,
        "style": "Punchy & Commanding",
        "ta_voice": "ta-SG-AnbuNeural",
        "en_voice": "en-US-EricNeural",
        "default_pitch": -10,
        "default_rate": -2,
        "sample": "Never give up! உங்கள் Hard Work மற்றும் நம்பிக்கை நிச்சயம் வெற்றி தரும்.",
    },
    {
        "id": "bilingual-raja",
        "name": "Raja",
        "language": "mix",
        "locale": "ta-en-LK",
        "region": "Classic Bass • Mix",
        "gender": "Male",
        "bold": True,
        "style": "Rich Storytelling Bass",
        "ta_voice": "ta-LK-KumarNeural",
        "en_voice": "en-US-RogerNeural",
        "default_pitch": -14,
        "default_rate": -8,
        "sample": "ஒரு காலத்தில் Royal Kingdom அருகே ஓர் அழகான தமிழ் கிராமம் இருந்தது.",
    },
    {
        "id": "bilingual-ashwin",
        "name": "Ashwin",
        "language": "mix",
        "locale": "ta-en-US",
        "region": "Podcast • Mix",
        "gender": "Male",
        "bold": True,
        "style": "Crisp Tech & YouTube",
        "ta_voice": "ta-IN-ValluvarNeural",
        "en_voice": "en-US-SteffanNeural",
        "default_pitch": -8,
        "default_rate": 0,
        "sample": "Hey guys! இந்த Video-வில் best AI tools பற்றி step-by-step-ஆகப் பார்க்கலாம்.",
    },
]

# Curated Neural Single-Language & Multilingual Voices (verified against live edge-tts catalog)
CURATED_VOICES: List[Dict[str, Any]] = [
    # Tamil Male (Bold & Regional)
    {
        "id": "ta-IN-ValluvarNeural",
        "name": "Valluvar",
        "language": "ta",
        "locale": "ta-IN",
        "region": "India",
        "gender": "Male",
        "bold": True,
        "style": "Bold & Authoritative",
        "sample": "தமிழ் மொழியில் தெளிவான மற்றும் கம்பீரமான குரல் மாற்றம்.",
    },
    {
        "id": "ta-MY-SuryaNeural",
        "name": "Surya",
        "language": "ta",
        "locale": "ta-MY",
        "region": "Malaysia",
        "gender": "Male",
        "bold": True,
        "style": "Dynamic & Strong",
        "sample": "செல்லா வாய்ஸ் ஏஐ மூலம் துல்லியமான ஒலிப்பதிவு.",
    },
    {
        "id": "ta-SG-AnbuNeural",
        "name": "Anbu",
        "language": "ta",
        "locale": "ta-SG",
        "region": "Singapore",
        "gender": "Male",
        "bold": True,
        "style": "Balanced & Firm",
        "sample": "புதிய தொழில்நுட்பத்துடன் தமிழ் குரல் உருவாக்கம்.",
    },
    {
        "id": "ta-LK-KumarNeural",
        "name": "Kumar",
        "language": "ta",
        "locale": "ta-LK",
        "region": "Sri Lanka",
        "gender": "Male",
        "bold": True,
        "style": "Steady & Deep",
        "sample": "இனி தமிழ் உரையை எளிதாக எம்பி3 கோப்பாக பதிவிறக்கலாம்.",
    },
    # Tamil Female
    {
        "id": "ta-IN-PallaviNeural",
        "name": "Pallavi",
        "language": "ta",
        "locale": "ta-IN",
        "region": "India",
        "gender": "Female",
        "bold": False,
        "style": "Warm & Natural",
        "sample": "வணக்கம்! செல்லா வாய்ஸ் ஏஐ-க்கு உங்களை வரவேற்கிறோம்.",
    },
    {
        "id": "ta-LK-SaranyaNeural",
        "name": "Saranya",
        "language": "ta",
        "locale": "ta-LK",
        "region": "Sri Lanka",
        "gender": "Female",
        "bold": False,
        "style": "Soft & Expressive",
        "sample": "உங்கள் உரையை உடனடியாக அழகான ஆடியோவாக மாற்றுங்கள்.",
    },
    {
        "id": "ta-SG-VenbaNeural",
        "name": "Venba",
        "language": "ta",
        "locale": "ta-SG",
        "region": "Singapore",
        "gender": "Female",
        "bold": False,
        "style": "Bright & Crisp",
        "sample": "இன்றைய நாள் உங்களுக்கு இனிய நாளாக அமைய வாழ்த்துக்கள்.",
    },
    {
        "id": "ta-MY-KaniNeural",
        "name": "Kani",
        "language": "ta",
        "locale": "ta-MY",
        "region": "Malaysia",
        "gender": "Female",
        "bold": False,
        "style": "Gentle & Melodic",
        "sample": "உங்கள் கதைகளையும் செய்திகளையும் குரலில் கேளுங்கள்.",
    },
    # Bold & Deep English / Multilingual Male Voices
    {
        "id": "en-US-BrianMultilingualNeural",
        "name": "Brian Multi",
        "language": "en",
        "locale": "en-US",
        "region": "Multilingual",
        "gender": "Male",
        "bold": True,
        "style": "Deep & Resonant",
        "sample": "Hello! I am Brian, a deep multilingual voice built for bold narration.",
    },
    {
        "id": "en-US-AndrewMultilingualNeural",
        "name": "Andrew Multi",
        "language": "en",
        "locale": "en-US",
        "region": "Multilingual",
        "gender": "Male",
        "bold": True,
        "style": "Warm & Commanding",
        "sample": "Welcome to Sella Voice AI. Natural multilingual voice for every creator.",
    },
    {
        "id": "en-AU-WilliamMultilingualNeural",
        "name": "William Multi",
        "language": "en",
        "locale": "en-AU",
        "region": "Multilingual",
        "gender": "Male",
        "bold": True,
        "style": "Strong & Expressive",
        "sample": "Crisp, bold audio tailored for stories, courses, and mixed passages.",
    },
    {
        "id": "en-US-ChristopherNeural",
        "name": "Christopher",
        "language": "en",
        "locale": "en-US",
        "region": "United States",
        "gender": "Male",
        "bold": True,
        "style": "Deep & Authoritative",
        "sample": "Delivering rich, commanding narration for documentaries and announcements.",
    },
    {
        "id": "en-US-RogerNeural",
        "name": "Roger",
        "language": "en",
        "locale": "en-US",
        "region": "United States",
        "gender": "Male",
        "bold": True,
        "style": "Rich Classic Bass",
        "sample": "Classic deep studio voice with timeless clarity and presence.",
    },
    {
        "id": "en-US-EricNeural",
        "name": "Eric",
        "language": "en",
        "locale": "en-US",
        "region": "United States",
        "gender": "Male",
        "bold": True,
        "style": "Bold & Punchy",
        "sample": "Sharp, energetic voice ready for YouTube intros and promos.",
    },
    {
        "id": "en-US-SteffanNeural",
        "name": "Steffan",
        "language": "en",
        "locale": "en-US",
        "region": "United States",
        "gender": "Male",
        "bold": True,
        "style": "Crisp Modern Male",
        "sample": "Clean, modern voice crafted for tech tutorials and podcasts.",
    },
    {
        "id": "en-GB-OliverNeural",
        "name": "Oliver",
        "language": "en",
        "locale": "en-GB",
        "region": "United Kingdom",
        "gender": "Male",
        "bold": True,
        "style": "Deep British Male",
        "sample": "Studio-grade British English narration with bold authority.",
    },
    {
        "id": "en-IN-PrabhatNeural",
        "name": "Prabhat",
        "language": "en",
        "locale": "en-IN",
        "region": "India",
        "gender": "Male",
        "bold": True,
        "style": "Calm & Professional",
        "sample": "Convert English and Tamil scripts to downloadable MP3 audio in seconds.",
    },
    {
        "id": "en-CA-LiamNeural",
        "name": "Liam",
        "language": "en",
        "locale": "en-CA",
        "region": "Canada",
        "gender": "Male",
        "bold": True,
        "style": "Clear & Confident",
        "sample": "Natural, confident male narration for clear presentations.",
    },
    {
        "id": "en-US-GuyNeural",
        "name": "Guy",
        "language": "en",
        "locale": "en-US",
        "region": "United States",
        "gender": "Male",
        "bold": True,
        "style": "Engaging & Strong",
        "sample": "Type or paste your script, pick a voice, and download crisp audio right away.",
    },
    # English Female
    {
        "id": "en-IN-NeerjaNeural",
        "name": "Neerja",
        "language": "en",
        "locale": "en-IN",
        "region": "India",
        "gender": "Female",
        "bold": False,
        "style": "Warm & Articulate",
        "sample": "Welcome to Sella Voice AI. Transform any text into studio-quality speech.",
    },
    {
        "id": "en-US-AriaNeural",
        "name": "Aria",
        "language": "en",
        "locale": "en-US",
        "region": "United States",
        "gender": "Female",
        "bold": False,
        "style": "Expressive & Conversational",
        "sample": "Hello! Bring your stories, tutorials, and podcasts to life with natural voice.",
    },
    {
        "id": "en-US-JennyNeural",
        "name": "Jenny",
        "language": "en",
        "locale": "en-US",
        "region": "United States",
        "gender": "Female",
        "bold": False,
        "style": "Friendly & Bright",
        "sample": "Clear, pleasant narration crafted for creators and educators.",
    },
    {
        "id": "en-GB-SoniaNeural",
        "name": "Sonia",
        "language": "en",
        "locale": "en-GB",
        "region": "United Kingdom",
        "gender": "Female",
        "bold": False,
        "style": "Refined & Classic",
        "sample": "Experience natural British English narration with Sella Voice AI.",
    },
    {
        "id": "en-AU-NatashaNeural",
        "name": "Natasha",
        "language": "en",
        "locale": "en-AU",
        "region": "Australia",
        "gender": "Female",
        "bold": False,
        "style": "Upbeat & Natural",
        "sample": "Seamless bilingual voice generation for Tamil and English creators.",
    },
]

BILINGUAL_MAP = {v["id"]: v for v in BILINGUAL_VOICES}
ALL_CURATED_MAP = {**{v["id"]: v for v in CURATED_VOICES}, **BILINGUAL_MAP}

REGION_LABELS = {
    "IN": "India",
    "LK": "Sri Lanka",
    "SG": "Singapore",
    "MY": "Malaysia",
    "US": "United States",
    "GB": "United Kingdom",
    "AU": "Australia",
    "CA": "Canada",
}

_voice_cache: Optional[List[Dict[str, Any]]] = None
_voice_cache_time: float = 0.0
CACHE_TTL_SECONDS = 3600

# Matches Tamil words/chars (including marks) or English Latin words
_TOKEN_RE = re.compile(r"([\u0B80-\u0BFF]+)|([A-Za-z]+)|([^\u0B80-\u0BFFA-Za-z]+)")


class SynthesizeRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=MAX_TEXT_LENGTH)
    voice: str = Field(default="bilingual-vikram")
    rate: int = Field(default=0, ge=-50, le=80, description="Speed percent adjustment")
    pitch: int = Field(default=0, ge=-25, le=25, description="Pitch Hz adjustment")
    volume: int = Field(default=0, ge=-50, le=50, description="Volume percent adjustment")
    filename: Optional[str] = Field(default=None, max_length=80)
    language: Optional[str] = Field(default="auto")
    auto_mix: bool = Field(
        default=True,
        description="Automatically switch between Tamil and English voices in mixed passages",
    )


def clamp(value: int, low: int, high: int) -> int:
    return max(low, min(high, value))


def detect_language(text: str) -> str:
    """Detect whether text is Tamil ('ta'), English ('en'), or mixed ('mix')."""
    tamil_chars = len(re.findall(r"[\u0B80-\u0BFF]", text))
    latin_chars = len(re.findall(r"[A-Za-z]", text))
    if tamil_chars == 0 and latin_chars == 0:
        return "en"
    if tamil_chars > 0 and latin_chars > 0:
        return "mix"
    if tamil_chars > 0:
        return "ta"
    return "en"


def split_bilingual_segments(text: str) -> List[Tuple[str, str]]:
    """
    Split a mixed Tamil+English passage into clean contiguous language segments:
    returns list of (lang, chunk_text) where lang is 'ta' or 'en'.
    Punctuation, numbers, and whitespace stay attached to the active run so
    speech cadence stays natural.
    """
    segments: List[Tuple[str, str]] = []
    current_lang: Optional[str] = None
    buffer: List[str] = []

    for match in _TOKEN_RE.finditer(text):
        ta_tok, en_tok, other_tok = match.groups()
        if ta_tok:
            tok_lang = "ta"
            tok = ta_tok
        elif en_tok:
            tok_lang = "en"
            tok = en_tok
        else:
            # Neutral punctuation / digits / whitespace stays with current segment
            tok_lang = current_lang
            tok = other_tok

        if tok_lang is None:
            buffer.append(tok)
            continue

        if current_lang is None:
            current_lang = tok_lang
            buffer.append(tok)
        elif tok_lang == current_lang:
            buffer.append(tok)
        else:
            seg_text = "".join(buffer).strip()
            if seg_text:
                segments.append((current_lang, seg_text))
            current_lang = tok_lang
            buffer = [tok]

    if buffer:
        final_lang = current_lang or "en"
        seg_text = "".join(buffer).strip()
        if seg_text:
            segments.append((final_lang, seg_text))

    # Drop any segment that has no spoken letters/digits (edge case: lone dashes)
    cleaned: List[Tuple[str, str]] = []
    for lang, chunk in segments:
        if re.search(r"[\u0B80-\u0BFFA-Za-z0-9]", chunk):
            cleaned.append((lang, chunk))
        elif cleaned:
            cleaned[-1] = (cleaned[-1][0], f"{cleaned[-1][1]} {chunk}")

    return cleaned or [(detect_language(text) if detect_language(text) != "mix" else "ta", text)]


def sanitize_filename(name: Optional[str], lang: str, ext: str = "mp3") -> str:
    """Produce a safe, readable download filename ending with the right audio extension."""
    clean_ext = "wav" if ext.lower().lstrip(".") == "wav" else "mp3"
    if name and name.strip():
        cleaned = re.sub(r'[<>:"/\\|?*\x00-\x1f]+', "-", name.strip())
        cleaned = re.sub(r"\s+", "-", cleaned).strip("-. ")
        cleaned = re.sub(r"\.(mp3|wav)$", "", cleaned, flags=re.IGNORECASE)
        if cleaned:
            return f"{cleaned[:60]}.{clean_ext}"
    timestamp = time.strftime("%Y%m%d-%H%M%S")
    label = "mixed" if lang == "mix" else ("tamil" if lang == "ta" else "english")
    return f"sella-voice-ai-{label}-{timestamp}.{clean_ext}"


def format_signed_percent(val: int) -> str:
    return f"+{val}%" if val >= 0 else f"{val}%"


def format_signed_hz(val: int) -> str:
    return f"+{val}Hz" if val >= 0 else f"{val}Hz"


def cleanup_old_audio(max_age_seconds: int = 3600, max_files: int = 100) -> None:
    """Keep generated_audio folder tidy without breaking active sessions."""
    try:
        files = sorted(
            [p for p in AUDIO_DIR.iterdir() if p.suffix.lower() in (".mp3", ".wav")],
            key=lambda p: p.stat().st_mtime,
            reverse=True,
        )
        now = time.time()
        for idx, path in enumerate(files):
            if idx >= max_files or (now - path.stat().st_mtime) > max_age_seconds:
                path.unlink(missing_ok=True)
    except OSError:
        pass


def find_audio_file(audio_id: str) -> Optional[Path]:
    for ext in ("mp3", "wav"):
        candidate = AUDIO_DIR / f"{audio_id}.{ext}"
        if candidate.exists():
            return candidate
    return None


async def synthesize_anand_clone(text: str, rate: int) -> Tuple[bytes, str, str]:
    """
    Synthesize Tamil, English, or mixed text in Anand's REAL cloned voice.
    Checks ElevenLabs Multilingual v2 first, then IndicF5 GPU endpoint.
    Never fakes Anand's voice with a different speaker.
    """
    api_key = os.environ.get("ELEVENLABS_API_KEY", "").strip()
    voice_id = os.environ.get("ANAND_VOICE_ID", "").strip()
    model_id = os.environ.get("ELEVENLABS_MODEL_ID", "eleven_multilingual_v2").strip()
    indicf5_url = os.environ.get("ANAND_INDICF5_URL", "").strip().rstrip("/")

    if api_key and voice_id:
        speed = clamp(int(round(100 + rate)), 70, 120) / 100.0
        payload = {
            "text": text,
            "model_id": model_id,
            "voice_settings": {
                "stability": 0.52,
                "similarity_boost": 0.85,
                "style": 0.30,
                "use_speaker_boost": True,
                "speed": speed,
            },
        }
        headers = {
            "xi-api-key": api_key,
            "Content-Type": "application/json",
            "Accept": "audio/mpeg",
        }
        url = f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}"
        async with httpx.AsyncClient(timeout=60) as client:
            resp = await client.post(url, json=payload, headers=headers)
            if resp.status_code != 200:
                raise RuntimeError(
                    f"ElevenLabs returned HTTP {resp.status_code}: {resp.text[:220]}"
                )
            return resp.content, "mp3", f"Anand Clone (ElevenLabs {model_id})"

    if indicf5_url:
        endpoint = f"{indicf5_url}/synthesize"
        async with httpx.AsyncClient(timeout=90) as client:
            resp = await client.post(endpoint, json={"text": text})
            if resp.status_code != 200:
                raise RuntimeError(
                    f"IndicF5 server returned HTTP {resp.status_code}: {resp.text[:220]}"
                )
            ctype = resp.headers.get("content-type", "").lower()
            ext = "mp3" if "mpeg" in ctype or "mp3" in ctype else "wav"
            return resp.content, ext, "Anand Clone (IndicF5 GPU)"

    raise HTTPException(
        status_code=503,
        detail=(
            "Anand's real cloned voice backend is not connected yet. "
            "See ANAND_VOICE_SETUP.md to connect either "
            "(1) ElevenLabs (set ELEVENLABS_API_KEY + ANAND_VOICE_ID), or "
            "(2) the free Google Colab IndicF5 notebook (set ANAND_INDICF5_URL)."
        ),
    )


async def fetch_live_voices() -> List[Dict[str, Any]]:
    """Fetch verified live bilingual, Tamil, and English voices from edge-tts with caching."""
    global _voice_cache, _voice_cache_time
    if _voice_cache and (time.time() - _voice_cache_time) < CACHE_TTL_SECONDS:
        return _voice_cache

    try:
        raw_voices = await asyncio.wait_for(edge_tts.list_voices(), timeout=10)
        live_ids = {v.get("ShortName", "") for v in raw_voices}
        selected: List[Dict[str, Any]] = []

        # Bilingual bold studio profiles first (only if both underlying voices are live)
        for profile in BILINGUAL_VOICES:
            if profile["ta_voice"] in live_ids and profile["en_voice"] in live_ids:
                selected.append(profile)

        # Curated single-language & multilingual voices
        for item in CURATED_VOICES:
            if item["id"] in live_ids:
                selected.append(item)

        # Include any extra live Tamil voices discovered dynamically
        seen = {v["id"] for v in selected}
        for v in raw_voices:
            short = v.get("ShortName", "")
            locale = v.get("Locale", "")
            if short in seen:
                continue
            if locale.startswith("ta-"):
                region_code = locale.split("-")[1] if "-" in locale else ""
                friendly = short.split("-")[-1].replace("Neural", "")
                gender = v.get("Gender", "Neutral")
                selected.append(
                    {
                        "id": short,
                        "name": friendly,
                        "language": "ta",
                        "locale": locale,
                        "region": REGION_LABELS.get(region_code, region_code),
                        "gender": gender,
                        "bold": gender == "Male",
                        "style": "Neural HD",
                        "sample": "வணக்கம்! செல்லா வாய்ஸ் ஏஐ மூலம் உரையை ஆடியோவாக மாற்றுங்கள்.",
                    }
                )
                seen.add(short)

        if selected:
            _voice_cache = selected
            _voice_cache_time = time.time()
            return selected
    except Exception:
        pass

    return BILINGUAL_VOICES + CURATED_VOICES


async def synthesize_with_edge(
    text: str, voice: str, rate: int, pitch: int, volume: int
) -> bytes:
    """Generate MP3 bytes using Microsoft Edge Neural TTS."""
    safe_rate = clamp(rate, -50, 100)
    safe_pitch = clamp(pitch, -50, 50)
    safe_vol = clamp(volume, -50, 50)

    communicate = edge_tts.Communicate(
        text=text,
        voice=voice,
        rate=format_signed_percent(safe_rate),
        pitch=format_signed_hz(safe_pitch),
        volume=format_signed_percent(safe_vol),
    )
    buffer = bytearray()
    async for chunk in communicate.stream():
        if chunk.get("type") == "audio":
            buffer.extend(chunk.get("data", b""))
    if not buffer:
        raise RuntimeError("Edge TTS returned empty audio stream.")
    return bytes(buffer)


async def synthesize_bilingual_edge(
    segments: List[Tuple[str, str]],
    ta_voice: str,
    en_voice: str,
    rate: int,
    pitch: int,
    volume: int,
) -> bytes:
    """Synthesize each Tamil/English segment with its matched voice and stitch MP3 bytes."""
    sem = asyncio.Semaphore(4)

    async def render_segment(lang: str, chunk: str) -> bytes:
        chosen = ta_voice if lang == "ta" else en_voice
        async with sem:
            return await synthesize_with_edge(chunk, chosen, rate, pitch, volume)

    parts = await asyncio.gather(*(render_segment(lang, chunk) for lang, chunk in segments))
    combined = b"".join(parts)
    if not combined:
        raise RuntimeError("Bilingual synthesis returned empty audio.")
    return combined


def synthesize_with_gtts(text: str, lang: str, slow: bool = False) -> bytes:
    """Fallback MP3 synthesis using Google Translate TTS."""
    tts_lang = "ta" if lang == "ta" else "en"
    buf = io.BytesIO()
    tts = gTTS(text=text, lang=tts_lang, slow=slow)
    tts.write_to_fp(buf)
    data = buf.getvalue()
    if not data:
        raise RuntimeError("gTTS returned empty audio stream.")
    return data


def resolve_voice_pair(
    voice_info: Dict[str, Any], detected_lang: str, auto_mix: bool
) -> Tuple[str, str, int, int]:
    """
    Return (ta_voice, en_voice, base_pitch, base_rate) for any selected voice.
    For bilingual studio profiles, uses the curated deep Tamil + bold English male pair.
    For single-language voices with auto_mix=True, pairs with a matching-gender partner.
    """
    if voice_info.get("language") == "mix":
        return (
            voice_info["ta_voice"],
            voice_info["en_voice"],
            int(voice_info.get("default_pitch", 0)),
            int(voice_info.get("default_rate", 0)),
        )

    vid = voice_info["id"]
    is_male = voice_info.get("gender") == "Male"
    if voice_info.get("language") == "ta":
        partner_en = "en-IN-PrabhatNeural" if is_male else "en-IN-NeerjaNeural"
        return (vid, partner_en, 0, 0)
    else:
        partner_ta = "ta-IN-ValluvarNeural" if is_male else "ta-IN-PallaviNeural"
        return (partner_ta, vid, 0, 0)


@app.get("/api/health")
async def health_check():
    return {
        "status": "ok",
        "service": "Sella Voice AI",
        "version": "1.3.0",
        "anand": get_anand_backend_status(),
    }


@app.get("/api/voices")
async def get_voices():
    base_voices = await fetch_live_voices()
    anand_entry = build_anand_voice_entry()
    voices = [anand_entry] + base_voices
    return {
        "voices": voices,
        "anand": get_anand_backend_status(),
        "counts": {
            "total": len(voices),
            "mix": sum(1 for v in voices if v["language"] == "mix"),
            "ta": sum(1 for v in voices if v["language"] == "ta"),
            "en": sum(1 for v in voices if v["language"] == "en"),
            "bold_male": sum(1 for v in voices if v.get("bold") and v.get("gender") == "Male"),
        },
    }


@app.post("/api/synthesize")
async def synthesize(req: SynthesizeRequest):
    text = req.text.strip()
    if not text:
        raise HTTPException(
            status_code=400, detail="Please enter some Tamil or English text to convert."
        )

    detected_lang = detect_language(text)

    # Real cloned "Anand" voice path (ElevenLabs Multilingual v2 or IndicF5 GPU)
    if req.voice == CUSTOM_CLONE_VOICE_ID:
        try:
            audio_bytes, audio_ext, engine_used = await synthesize_anand_clone(text, req.rate)
        except HTTPException:
            raise
        except Exception as clone_err:
            raise HTTPException(
                status_code=502,
                detail=f"Anand voice clone request failed: {clone_err}",
            )

        audio_id = uuid.uuid4().hex
        out_path = AUDIO_DIR / f"{audio_id}.{audio_ext}"
        out_path.write_bytes(audio_bytes)
        cleanup_old_audio()

        download_name = sanitize_filename(
            req.filename or f"anand-voice-{time.strftime('%Y%m%d-%H%M%S')}",
            detected_lang,
            ext=audio_ext,
        )
        short_hash = hashlib.sha256(audio_bytes).hexdigest()[:8]

        return {
            "id": audio_id,
            "audio_url": f"/api/audio/{audio_id}",
            "download_url": f"/api/audio/{audio_id}?download=1&name={quote(download_name)}",
            "filename": download_name,
            "format": audio_ext,
            "size_bytes": len(audio_bytes),
            "voice": build_anand_voice_entry(),
            "detected_language": detected_lang,
            "effective_language": detected_lang,
            "segments_count": 1,
            "engine": engine_used,
            "char_count": len(text),
            "word_count": len(text.split()),
            "checksum": short_hash,
            "warning": None,
            "created_at": int(time.time()),
        }

    voices = await fetch_live_voices()
    valid_ids = {v["id"]: v for v in voices}

    voice_id = req.voice
    if voice_id not in valid_ids:
        if detected_lang == "mix":
            voice_id = "bilingual-vikram"
        elif detected_lang == "ta":
            voice_id = "ta-IN-ValluvarNeural"
        else:
            voice_id = "en-US-ChristopherNeural"

    voice_info = valid_ids.get(voice_id) or ALL_CURATED_MAP.get(voice_id) or BILINGUAL_VOICES[0]
    ta_voice, en_voice, base_pitch, base_rate = resolve_voice_pair(
        voice_info, detected_lang, req.auto_mix
    )

    effective_pitch = clamp(base_pitch + req.pitch, -50, 50)
    effective_rate = clamp(base_rate + req.rate, -50, 100)
    effective_vol = clamp(req.volume, -50, 50)

    is_bilingual_profile = voice_info.get("language") == "mix"
    use_mixed_pipeline = (detected_lang == "mix" and req.auto_mix) or (
        is_bilingual_profile and detected_lang == "mix"
    )

    segments_count = 1
    engine_used = "Neural HD (Edge TTS)"
    warning: Optional[str] = None
    effective_lang = detected_lang

    try:
        if use_mixed_pipeline:
            segments = split_bilingual_segments(text)
            segments_count = len(segments)
            if segments_count > 1:
                audio_bytes = await asyncio.wait_for(
                    synthesize_bilingual_edge(
                        segments, ta_voice, en_voice, effective_rate, effective_pitch, effective_vol
                    ),
                    timeout=60,
                )
                engine_used = f"Neural HD Mix ({segments_count} segments)"
                effective_lang = "mix"
            else:
                only_lang = segments[0][0]
                chosen_voice = ta_voice if only_lang == "ta" else en_voice
                audio_bytes = await asyncio.wait_for(
                    synthesize_with_edge(
                        text, chosen_voice, effective_rate, effective_pitch, effective_vol
                    ),
                    timeout=45,
                )
                effective_lang = only_lang
        else:
            # Single-language path
            if is_bilingual_profile:
                chosen_voice = ta_voice if detected_lang == "ta" else en_voice
                effective_lang = detected_lang
            else:
                chosen_voice = voice_info["id"]
                effective_lang = voice_info["language"]
            audio_bytes = await asyncio.wait_for(
                synthesize_with_edge(
                    text, chosen_voice, effective_rate, effective_pitch, effective_vol
                ),
                timeout=45,
            )
    except Exception as edge_err:
        # Seamless fallback to gTTS so user always gets downloadable audio
        try:
            fallback_lang = "ta" if detected_lang in ("ta", "mix") else "en"
            audio_bytes = await asyncio.to_thread(
                synthesize_with_gtts, text, fallback_lang, effective_rate <= -20
            )
            engine_used = "Standard (gTTS Fallback)"
            warning = (
                "Neural voice service was temporarily unavailable, so Standard voice was used."
            )
        except Exception as gtts_err:
            raise HTTPException(
                status_code=503,
                detail=(
                    f"Audio generation failed. Please check your internet connection and try again. "
                    f"(Neural: {edge_err}; Fallback: {gtts_err})"
                ),
            )

    audio_id = uuid.uuid4().hex
    out_path = AUDIO_DIR / f"{audio_id}.mp3"
    out_path.write_bytes(audio_bytes)
    cleanup_old_audio()

    download_name = sanitize_filename(req.filename, effective_lang)
    short_hash = hashlib.sha256(audio_bytes).hexdigest()[:8]

    return {
        "id": audio_id,
        "audio_url": f"/api/audio/{audio_id}",
        "download_url": f"/api/audio/{audio_id}?download=1&name={quote(download_name)}",
        "filename": download_name,
        "format": "mp3",
        "size_bytes": len(audio_bytes),
        "voice": voice_info,
        "detected_language": detected_lang,
        "effective_language": effective_lang,
        "segments_count": segments_count,
        "engine": engine_used,
        "char_count": len(text),
        "word_count": len(text.split()),
        "checksum": short_hash,
        "warning": warning,
        "created_at": int(time.time()),
    }


@app.get("/api/audio/{audio_id}")
async def get_audio(
    audio_id: str,
    download: int = Query(default=0),
    name: Optional[str] = Query(default=None),
):
    if not re.fullmatch(r"[a-f0-9]{32}", audio_id):
        raise HTTPException(status_code=400, detail="Invalid audio ID.")

    file_path = find_audio_file(audio_id)
    if not file_path:
        raise HTTPException(status_code=404, detail="Audio file expired or not found.")

    ext = file_path.suffix.lower().lstrip(".")
    media_type = "audio/wav" if ext == "wav" else "audio/mpeg"

    if download:
        safe_name = sanitize_filename(name, "ta", ext=ext)
        ascii_fallback = re.sub(r"[^\x20-\x7E]+", "-", safe_name).strip("-")
        if not ascii_fallback or ascii_fallback in (".mp3", ".wav"):
            ascii_fallback = f"sella-voice-ai-audio.{ext}"
        encoded_name = quote(safe_name)
        return FileResponse(
            path=file_path,
            media_type=media_type,
            headers={
                "Content-Disposition": (
                    f'attachment; filename="{ascii_fallback}"; '
                    f"filename*=UTF-8''{encoded_name}"
                )
            },
        )

    return FileResponse(
        path=file_path,
        media_type=media_type,
        headers={"Cache-Control": "public, max-age=3600"},
    )


@app.delete("/api/audio/{audio_id}")
async def delete_audio(audio_id: str):
    if not re.fullmatch(r"[a-f0-9]{32}", audio_id):
        raise HTTPException(status_code=400, detail="Invalid audio ID.")
    file_path = find_audio_file(audio_id)
    if file_path:
        file_path.unlink(missing_ok=True)
    return {"deleted": True, "id": audio_id}


# Serve static frontend
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/")
async def index():
    return FileResponse(STATIC_DIR / "index.html")


if __name__ == "__main__":
    import uvicorn

    port = int(os.environ.get("PORT", "8000"))
    host = os.environ.get("HOST", "127.0.0.1")
    print(f"\n  Sella Voice AI is running at: http://{host}:{port}\n")
    uvicorn.run("server:app", host=host, port=port, reload=False)
