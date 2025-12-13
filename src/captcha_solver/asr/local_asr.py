# -*- coding: utf-8 -*-
"""Local ASR helpers for reCAPTCHA audio challenges.

Provides an async transcribe() compatible with RecaptchaV2Solver.
Prefers faster-whisper; falls back to openai-whisper if unavailable.
"""
from __future__ import annotations

import asyncio
import logging
import tempfile
import re
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)

try:
    import speech_recognition as sr  # type: ignore
    _HAS_SR = True
except Exception:
    _HAS_SR = False

try:
    import pocketsphinx  # type: ignore  # noqa: F401
    _HAS_SPHINX = True
except Exception:
    _HAS_SPHINX = False

try:
    from pydub import AudioSegment  # type: ignore
    _HAS_PYDUB = True
except Exception:
    _HAS_PYDUB = False

_WHISPER_IMPL: Optional[str] = None  # "faster" or "openai"
_WHISPER_MODEL = None

_WORD2DIGIT = {
    "zero": "0", "oh": "0", "o": "0",
    "one": "1", "two": "2", "to": "2", "too": "2",
    "three": "3", "four": "4", "for": "4",
    "five": "5", "six": "6", "seven": "7",
    "eight": "8", "ate": "8", "nine": "9",
}


def _ensure_model(model_size: str = "small", device: str = "cpu", compute_type: str = "int8"):  # noqa: D401
    """Load whisper model once (prefer faster-whisper)."""
    global _WHISPER_IMPL, _WHISPER_MODEL
    if _WHISPER_MODEL is not None:
        return
    try:
        from faster_whisper import WhisperModel  # type: ignore

        _WHISPER_IMPL = "faster"
        _WHISPER_MODEL = WhisperModel(model_size, device=device, compute_type=compute_type)
    except Exception:
        import whisper  # type: ignore

        _WHISPER_IMPL = "openai"
        _WHISPER_MODEL = whisper.load_model(model_size, device=device)


def _normalize_digits(text: str) -> str:
    """Extract digits from free-form ASR text (robust for reCAPTCHA)."""
    text = text.lower().strip()
    # Replace word numbers with digits
    tokens = re.findall(r"[a-zA-Z]+|\d", text)
    out: list[str] = []
    for t in tokens:
        if t.isdigit():
            out.append(t)
        else:
            out.append(_WORD2DIGIT.get(t, ""))
    joined = "".join(out)
    # Fallback: if nothing, keep only digits from original
    if not joined:
        joined = "".join(re.findall(r"\d", text))
    return joined


async def transcribe_whisper_local(audio_bytes: bytes, language: str = "en", model_size: str = "base") -> str:
    """Transcribe mp3/ogg bytes locally using Whisper.

    Returns the raw transcribed text (reCAPTCHA audio is now phrases, not digits).
    """
    _ensure_model(model_size=model_size)

    # Write temp file (mp3)
    with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as f:
        f.write(audio_bytes)
        tmp_path = Path(f.name)

    try:
        if _WHISPER_IMPL == "faster":
            def _run() -> str:
                assert _WHISPER_MODEL is not None
                segments, _info = _WHISPER_MODEL.transcribe(
                    str(tmp_path), 
                    language=language,
                    beam_size=5,
                    vad_filter=True,  # 过滤静音部分
                )
                text = " ".join(s.text for s in segments)
                return text.strip()

            raw = await asyncio.to_thread(_run)
        else:
            def _run() -> str:
                assert _WHISPER_MODEL is not None
                result = _WHISPER_MODEL.transcribe(
                    str(tmp_path), 
                    language=language,
                    fp16=False,  # CPU 兼容
                )
                return result.get("text", "").strip()

            raw = await asyncio.to_thread(_run)

        logger.info(f"[Whisper] Raw transcription: '{raw}'")
        return raw
    finally:
        try:
            tmp_path.unlink(missing_ok=True)
        except Exception:
            pass


async def transcribe_pocketsphinx(
    audio_bytes: bytes,
    language: str = "en-US",
    digits_only: bool = False,
) -> str:
    """Transcribe using offline PocketSphinx via SpeechRecognition.recognize_sphinx.

    Requires: pip install pocketsphinx SpeechRecognition pydub; ffmpeg for mp3/ogg decoding.
    """
    logger.info(f"[PocketSphinx] Starting transcription, audio_bytes size: {len(audio_bytes)} bytes")
    
    if not (_HAS_SR and _HAS_PYDUB and _HAS_SPHINX):
        logger.error("[PocketSphinx] Missing dependencies: SR=%s, pydub=%s, sphinx=%s", _HAS_SR, _HAS_PYDUB, _HAS_SPHINX)
        raise RuntimeError("PocketSphinx/SpeechRecognition/pydub not installed")

    # Write temp file and convert to wav
    with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as f_in:
        f_in.write(audio_bytes)
        in_path = Path(f_in.name)
    out_path = in_path.with_suffix(".wav")
    logger.info(f"[PocketSphinx] Temp files: in={in_path}, out={out_path}")

    try:
        def _convert_and_transcribe() -> tuple[str, float, int, int]:
            # Convert MP3 to WAV
            logger.info("[PocketSphinx] Converting audio to WAV...")
            seg = AudioSegment.from_file(in_path)  # auto-detect format
            duration_sec = len(seg) / 1000.0
            sample_rate = seg.frame_rate
            channels = seg.channels
            logger.info(f"[PocketSphinx] Audio info: duration={duration_sec:.2f}s, sample_rate={sample_rate}Hz, channels={channels}")
            
            seg.export(out_path, format="wav")
            logger.info(f"[PocketSphinx] WAV exported to {out_path}")
            
            # Recognize with PocketSphinx
            recognizer = sr.Recognizer()
            with sr.AudioFile(str(out_path)) as source:
                audio = recognizer.record(source)
            logger.info(f"[PocketSphinx] Audio loaded, starting recognition...")
            
            # Sphinx recognition
            try:
                text = recognizer.recognize_sphinx(audio)
                logger.info(f"[PocketSphinx] Raw recognition result: '{text}'")
            except sr.UnknownValueError:
                logger.warning("[PocketSphinx] Could not understand audio (UnknownValueError)")
                text = ""
            except sr.RequestError as e:
                logger.error(f"[PocketSphinx] Request error: {e}")
                text = ""
            
            return text, duration_sec, sample_rate, channels

        raw, duration, sample_rate, channels = await asyncio.to_thread(_convert_and_transcribe)
        
        # Normalize result
        normalized = _normalize_digits(raw) if digits_only else raw
        logger.info(f"[PocketSphinx] Final result: raw='{raw}' -> normalized='{normalized}' (digits_only={digits_only})")
        
        return normalized
    except Exception as e:
        logger.exception(f"[PocketSphinx] Transcription failed: {e}")
        raise
    finally:
        try:
            in_path.unlink(missing_ok=True)
        except Exception:
            pass
        try:
            out_path.unlink(missing_ok=True)
        except Exception:
            pass
