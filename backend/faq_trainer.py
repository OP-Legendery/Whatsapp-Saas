
"""faq_trainer.py — BotSphere AI Phase 4: FAQ document upload + retrieval
 
Lets a customer upload a PDF/DOCX/TXT; we chunk the content into
small overlapping passages, embed them, and store the vectors.
The bot then answers free-text questions by retrieving the top-k
passages and asking the LLM to synthesise a reply grounded in them.
 
Collections:
  faq_docs      {doc_id, phone_number_id, filename, mime, bytes_len,
                 status, chunks_count, created_at}
  faq_chunks    {chunk_id, doc_id, phone_number_id, idx, text,
                 embedding (list[float])}
 
Dependencies (all optional — module falls back to text search if any
are missing):
  • openai embeddings  — for semantic retrieval
  • pypdf              — pdf parsing
  • docx2txt           — docx parsing
"""
from __future__ import annotations
 
import logging
import os
import re
import uuid
from datetime import datetime, timezone
from io import BytesIO
from typing import Any, Dict, List, Optional, Tuple
 
import httpx
 
from models import db
from utils import with_db_retry
 
logger = logging.getLogger(__name__)
 
faq_docs   = db["faq_docs"]
faq_chunks = db["faq_chunks"]
 
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
OPENAI_BASE_URL = os.getenv("OPENAI_BASE_URL",
                            "https://api.openai.com/v1")
EMBED_MODEL = os.getenv("OPENAI_EMBED_MODEL", "text-embedding-3-small")
CHAT_MODEL  = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
 
CHUNK_SIZE = 800
CHUNK_OVERLAP = 120
 
 
# ═════════════════════════════════════════════════════════════════
# TEXT EXTRACTION
# ═════════════════════════════════════════════════════════════════
 
def _extract_text(filename: str, data: bytes) -> str:
    lower = filename.lower()
    if lower.endswith(".txt") or lower.endswith(".md"):
        return data.decode("utf-8", errors="replace")
    if lower.endswith(".pdf"):
        try:
            from pypdf import PdfReader  # type: ignore
        except ImportError:
            logger.warning("pypdf not installed; cannot parse PDF")
            return ""
        reader = PdfReader(BytesIO(data))
        return "\n".join((p.extract_text() or "") for p in reader.pages)
    if lower.endswith(".docx"):
        try:
            import docx2txt  # type: ignore
        except ImportError:
            logger.warning("docx2txt not installed; cannot parse DOCX")
            return ""
        return docx2txt.process(BytesIO(data)) or ""
    # Unknown — try utf-8 best effort
    try:
        return data.decode("utf-8", errors="replace")
    except Exception:
        return ""
 
 
def _chunk(text: str,
           size: int = CHUNK_SIZE,
           overlap: int = CHUNK_OVERLAP) -> List[str]:
    text = re.sub(r"\s+", " ", text).strip()
    if not text:
        return []
    chunks: List[str] = []
    i = 0
    while i < len(text):
        chunks.append(text[i:i + size])
        i += size - overlap
    return chunks
 
 
# ═════════════════════════════════════════════════════════════════
# EMBEDDINGS
# ═════════════════════════════════════════════════════════════════
 
async def _embed(texts: List[str]) -> Optional[List[List[float]]]:
    if not OPENAI_API_KEY or not texts:
        return None
    body = {"input": texts, "model": EMBED_MODEL}
    try:
        async with httpx.AsyncClient(timeout=60.0) as client:
            r = await client.post(
                f"{OPENAI_BASE_URL}/embeddings",
                headers={"Authorization": f"Bearer {OPENAI_API_KEY}"},
                json=body,
            )
            if r.status_code >= 300:
                logger.warning("embed non-2xx %s", r.status_code)
                return None
            data = r.json()
            return [row["embedding"] for row in data["data"]]
    except Exception:
        logger.exception("embedding failed")
        return None
 
 
# ═════════════════════════════════════════════════════════════════
# INGEST
# ═════════════════════════════════════════════════════════════════
 
async def ingest_document(phone_number_id: str,
                          filename: str,
                          data: bytes,
                          mime: str = "") -> Dict[str, Any]:
    doc_id = str(uuid.uuid4())
    text = _extract_text(filename, data)
    if not text.strip():
        return {"ok": False, "reason": "no_text_extracted"}
    chunks = _chunk(text)
    if not chunks:
        return {"ok": False, "reason": "no_chunks"}
 
    embeds = await _embed(chunks)  # may be None in fallback mode
    now = datetime.now(timezone.utc)
 
    await with_db_retry(faq_docs.insert_one)({
        "doc_id": doc_id,
        "phone_number_id": phone_number_id,
        "filename": filename,
        "mime": mime,
        "bytes_len": len(data),
        "status": "ready" if embeds else "ready_no_embed",
        "chunks_count": len(chunks),
        "created_at": now,
    })
 
    docs = []
    for idx, chunk in enumerate(chunks):
        docs.append({
            "chunk_id": str(uuid.uuid4()),
            "doc_id": doc_id,
            "phone_number_id": phone_number_id,
            "idx": idx,
            "text": chunk,
            "embedding": embeds[idx] if embeds else None,
            "created_at": now,
        })
    if docs:
        await with_db_retry(faq_chunks.insert_many)(docs)
    return {"ok": True, "doc_id": doc_id, "chunks": len(chunks),
            "embedded": bool(embeds)}
 
 
async def list_documents(phone_number_id: str) -> List[Dict]:
    cur = faq_docs.find({"phone_number_id": phone_number_id},
                        {"_id": 0}).sort("created_at", -1)
    return await with_db_retry(cur.to_list)(length=500)
 
 
async def delete_document(doc_id: str) -> Dict:
    await with_db_retry(faq_chunks.delete_many)({"doc_id": doc_id})
    res = await with_db_retry(faq_docs.delete_one)({"doc_id": doc_id})
    return {"ok": res.deleted_count > 0}
 
 
# ═════════════════════════════════════════════════════════════════
# RETRIEVAL + ANSWER
# ═════════════════════════════════════════════════════════════════
 
def _cosine(a: List[float], b: List[float]) -> float:
    num = sum(x * y for x, y in zip(a, b))
    da  = sum(x * x for x in a) ** 0.5
    db  = sum(y * y for y in b) ** 0.5
    return num / (da * db) if da and db else 0.0
 
 
async def _search(phone_number_id: str, query: str,
                  k: int = 4) -> List[Dict]:
    q_embed_list = await _embed([query])
    q_embed = q_embed_list[0] if q_embed_list else None
 
    cur = faq_chunks.find({"phone_number_id": phone_number_id},
                          {"_id": 0})
    rows = await with_db_retry(cur.to_list)(length=5000)
    if not rows:
        return []
 
    scored: List[Tuple[float, Dict]] = []
    if q_embed:
        for row in rows:
            if row.get("embedding"):
                scored.append((_cosine(q_embed, row["embedding"]), row))
    if not scored:
        # Fallback: keyword scoring
        tokens = [t for t in re.findall(r"[a-z0-9]+", query.lower())
                  if len(t) > 2]
        for row in rows:
            body = (row.get("text") or "").lower()
            s = sum(body.count(t) for t in tokens)
            if s:
                scored.append((float(s), row))
 
    scored.sort(key=lambda x: -x[0])
    return [r for _, r in scored[:k]]
 
 
async def answer_question(phone_number_id: str,
                          question: str) -> Dict[str, Any]:
    hits = await _search(phone_number_id, question, k=4)
    if not hits:
        return {"ok": False, "reason": "no_context",
                "answer": "I don't have that information yet. "
                          "Could you rephrase or ask something else?"}
    context = "\n\n---\n\n".join(h["text"] for h in hits)
 
    if not OPENAI_API_KEY:
        # Fallback: return the top snippet trimmed
        snippet = hits[0]["text"][:400]
        return {"ok": True, "answer": snippet,
                "sources": [h["chunk_id"] for h in hits]}
 
    prompt = (
        "Answer the customer's question using ONLY the information in "
        "the context below. If the answer is not there, say you're not "
        "sure and offer to connect them to a human.\n\n"
        f"Context:\n{context}\n\nQuestion: {question}"
    )
    body = {
        "model": CHAT_MODEL,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.2,
        "max_tokens": 350,
    }
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            r = await client.post(
                f"{OPENAI_BASE_URL}/chat/completions",
                headers={"Authorization": f"Bearer {OPENAI_API_KEY}"},
                json=body,
            )
            data = r.json()
            text = data["choices"][0]["message"]["content"].strip()
            return {"ok": True, "answer": text,
                    "sources": [h["chunk_id"] for h in hits]}
    except Exception:
        logger.exception("answer_question failed")
        return {"ok": True, "answer": hits[0]["text"][:400],
                "sources": [h["chunk_id"] for h in hits]}