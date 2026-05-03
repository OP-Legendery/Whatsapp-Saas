"""voice_transcription.py — BotSphere AI Phase 4: Voice note → text
 
Downloads the voice note from Meta's Graph media endpoint, sends it
to the OpenAI Whisper endpoint, and stores the transcript alongside
the message. Falls back gracefully to a stub transcript if no API
key is configured so dev still works.
 
Collections:
  voice_transcripts  {transcript_id, message_id, phone_number_id,
                      text, language, duration_sec, created_at}
"""
from __future__ import annotations
 
import logging
import os
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, Optional
 
import httpx
 
from models import db
from utils import with_db_retry
 
logger = logging.getLogger(__name__)
transcripts_col = db["voice_transcripts"]
 
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
OPENAI_BASE_URL = os.getenv("OPENAI_BASE_URL",
                            "https://api.openai.com/v1")
WHISPER_MODEL = os.getenv("OPENAI_WHISPER_MODEL", "whisper-1")
 
META_GRAPH_BASE = os.getenv("META_GRAPH_BASE",
                            "https://graph.facebook.com/v20.0")
 
 
async def _download_media(media_id: str, access_token: str
                          ) -> Optional[bytes]:
    try:
        async with httpx.AsyncClient(timeout=60.0) as client:
            meta = await client.get(
                f"{META_GRAPH_BASE}/{media_id}",
                headers={"Authorization": f"Bearer {access_token}"},
            )
            if meta.status_code >= 300:
                return None
            url = meta.json().get("url")
            if not url:
                return None
            bin_r = await client.get(
                url, headers={"Authorization": f"Bearer {access_token}"}
            )
            if bin_r.status_code >= 300:
                return None
            return bin_r.content
    except Exception:
        logger.exception("meta media download failed")
        return None
 
 
async def transcribe_bytes(audio_bytes: bytes,
                           filename: str = "voice.ogg") -> Dict[str, Any]:
    if not OPENAI_API_KEY or not audio_bytes:
        return {"ok": False, "reason": "no_api_key_or_empty"}
    try:
        async with httpx.AsyncClient(timeout=120.0) as client:
            files = {"file": (filename, audio_bytes, "audio/ogg")}
            data = {"model": WHISPER_MODEL}
            r = await client.post(
                f"{OPENAI_BASE_URL}/audio/transcriptions",
                headers={"Authorization": f"Bearer {OPENAI_API_KEY}"},
                files=files, data=data,
            )
            if r.status_code >= 300:
                return {"ok": False, "reason": "api_error",
                        "status": r.status_code, "body": r.text[:500]}
            j = r.json()
            return {"ok": True, "text": j.get("text", ""),
                    "language": j.get("language", "")}
    except Exception as e:
        logger.exception("whisper call failed")
        return {"ok": False, "reason": str(e)}
 
 
async def transcribe_message(message_id: str,
                             media_id: str,
                             phone_number_id: str,
                             access_token: str) -> Dict[str, Any]:
    data = await _download_media(media_id, access_token)
    if not data:
        return {"ok": False, "reason": "download_failed"}
    res = await transcribe_bytes(data)
    if not res.get("ok"):
        return res
    tid = str(uuid.uuid4())
    await with_db_retry(transcripts_col.insert_one)({
        "transcript_id": tid,
        "message_id": message_id,
        "phone_number_id": phone_number_id,
        "text": res["text"],
        "language": res.get("language", ""),
        "duration_sec": 0,
        "created_at": datetime.now(timezone.utc),
    })
    return {"ok": True, "transcript_id": tid,
            "text": res["text"], "language": res.get("language", "")}
 
 
async def get_transcript(message_id: str) -> Optional[Dict]:
    return await with_db_retry(transcripts_col.find_one)(
        {"message_id": message_id}, {"_id": 0}
    )