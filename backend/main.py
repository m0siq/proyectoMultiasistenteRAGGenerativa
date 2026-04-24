"""
main.py - FastAPI application for the RAG Assistants MVP.

Provides endpoints for:
- Creating and listing assistants
- Uploading documents (PDF/TXT) for vectorization
- Chat with RAG-powered responses and persistent history
"""

import os
import json
import shutil
import tempfile
import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Depends, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from dotenv import load_dotenv

# --- Load environment variables FIRST (before importing rag_engine) ---
# rag_engine.py reads env vars as module-level constants at import time,
# so .env must be loaded before that import executes.
_env_path = Path(__file__).parent / ".env"
load_dotenv(dotenv_path=_env_path, override=True)

from database import init_db, get_db, Assistant, ChatMessage
from schemas import (
    AssistantCreate,
    AssistantResponse,
    ChatRequest,
    ChatResponse,
    ChatMessageResponse,
    UploadResponse,
)
from rag_engine import process_and_store_file, query_rag, delete_assistant_documents

# --- Logging ---
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# --- Lifespan: initialize DB on startup ---
@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    logger.info("Database initialized.")
    yield


# --- FastAPI App ---
app = FastAPI(
    title="RAG Assistants API",
    description="API para gestionar asistentes RAG personalizados con aislamiento multitenancy.",
    version="1.0.0",
    lifespan=lifespan,
)

# --- CORS for frontend ---
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# =========================================================================
# ASSISTANT ENDPOINTS
# =========================================================================

@app.post("/assistants", response_model=AssistantResponse, status_code=201)
def create_assistant(data: AssistantCreate, db: Session = Depends(get_db)):
    """Create a new RAG assistant with a custom system prompt."""
    assistant = Assistant(
        name=data.name,
        system_prompt=data.system_prompt or "",
        description=data.description or "",
    )
    db.add(assistant)
    db.commit()
    db.refresh(assistant)
    logger.info(f"Created assistant: {assistant.id} - {assistant.name}")
    return assistant


@app.get("/assistants", response_model=list[AssistantResponse])
def list_assistants(db: Session = Depends(get_db)):
    """List all available assistants."""
    return db.query(Assistant).order_by(Assistant.created_at.desc()).all()


@app.get("/assistants/{assistant_id}", response_model=AssistantResponse)
def get_assistant(assistant_id: str, db: Session = Depends(get_db)):
    """Get a specific assistant by ID."""
    assistant = db.query(Assistant).filter(Assistant.id == assistant_id).first()
    if not assistant:
        raise HTTPException(status_code=404, detail="Asistente no encontrado")
    return assistant


@app.delete("/assistants/{assistant_id}", status_code=204)
def delete_assistant(assistant_id: str, db: Session = Depends(get_db)):
    """Delete an assistant and all its associated data."""
    assistant = db.query(Assistant).filter(Assistant.id == assistant_id).first()
    if not assistant:
        raise HTTPException(status_code=404, detail="Asistente no encontrado")

    # Clean up vector store
    try:
        deleted_chunks = delete_assistant_documents(assistant_id)
        logger.info(f"Deleted {deleted_chunks} chunks from ChromaDB for assistant {assistant_id}")
    except Exception as e:
        logger.warning(f"Error cleaning ChromaDB for assistant {assistant_id}: {e}")

    db.delete(assistant)
    db.commit()
    logger.info(f"Deleted assistant: {assistant_id}")


# =========================================================================
# DOCUMENT UPLOAD ENDPOINT
# =========================================================================

@app.post("/assistants/{assistant_id}/upload", response_model=UploadResponse)
async def upload_documents(
    assistant_id: str,
    files: list[UploadFile] = File(...),
    db: Session = Depends(get_db),
):
    """
    Upload PDF or TXT files to be vectorized and stored for a specific assistant.
    Each chunk is tagged with the assistant_id metadata for isolation.
    """
    # Verify assistant exists
    assistant = db.query(Assistant).filter(Assistant.id == assistant_id).first()
    if not assistant:
        raise HTTPException(status_code=404, detail="Asistente no encontrado")

    processed_files = []
    total_chunks = 0

    for upload_file in files:
        # Validate file type
        ext = os.path.splitext(upload_file.filename)[1].lower()
        if ext not in (".pdf", ".txt"):
            raise HTTPException(
                status_code=400,
                detail=f"Tipo de archivo no soportado: {upload_file.filename}. Solo PDF y TXT.",
            )

        # Save to temp file for processing
        with tempfile.NamedTemporaryFile(delete=False, suffix=ext) as tmp:
            content = await upload_file.read()
            tmp.write(content)
            tmp_path = tmp.name

        try:
            chunks = process_and_store_file(
                file_path=tmp_path,
                file_name=upload_file.filename,
                assistant_id=assistant_id,
            )
            total_chunks += chunks
            processed_files.append(upload_file.filename)
            logger.info(f"Processed '{upload_file.filename}': {chunks} chunks")
        except Exception as e:
            logger.error(f"Error processing '{upload_file.filename}': {e}")
            raise HTTPException(
                status_code=500,
                detail=f"Error procesando '{upload_file.filename}': {str(e)}",
            )
        finally:
            os.unlink(tmp_path)

    return UploadResponse(
        message=f"Se procesaron {len(processed_files)} archivo(s) correctamente.",
        files_processed=processed_files,
        total_chunks=total_chunks,
    )


# =========================================================================
# CHAT ENDPOINTS
# =========================================================================

@app.post("/assistants/{assistant_id}/chat", response_model=ChatResponse)
def chat_with_assistant(
    assistant_id: str,
    data: ChatRequest,
    db: Session = Depends(get_db),
):
    """
    Send a message to an assistant. The RAG engine retrieves context
    from ONLY this assistant's documents (multitenancy isolation)
    and generates a response using GPT-4o-mini with chat history.
    """
    # Verify assistant exists
    assistant = db.query(Assistant).filter(Assistant.id == assistant_id).first()
    if not assistant:
        raise HTTPException(status_code=404, detail="Asistente no encontrado")

    # Get chat history from DB
    history_records = (
        db.query(ChatMessage)
        .filter(ChatMessage.assistant_id == assistant_id)
        .order_by(ChatMessage.timestamp.asc())
        .all()
    )
    chat_history = [
        {"role": msg.role, "content": msg.content}
        for msg in history_records
    ]

    # Save user message
    user_msg = ChatMessage(
        assistant_id=assistant_id,
        role="user",
        content=data.message,
        sources="",
    )
    db.add(user_msg)
    db.commit()

    # Query RAG engine
    try:
        result = query_rag(
            assistant_id=assistant_id,
            user_message=data.message,
            system_prompt=assistant.system_prompt,
            chat_history=chat_history,
        )
    except Exception as e:
        logger.error(f"RAG query error for assistant {assistant_id}: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Error en el motor RAG: {str(e)}",
        )

    # Save bot response
    bot_msg = ChatMessage(
        assistant_id=assistant_id,
        role="bot",
        content=result["answer"],
        sources=json.dumps(result["sources"]),
    )
    db.add(bot_msg)
    db.commit()
    db.refresh(bot_msg)

    return ChatResponse(
        answer=result["answer"],
        sources=result["sources"],
        message_id=bot_msg.id,
    )


@app.get("/assistants/{assistant_id}/history", response_model=list[ChatMessageResponse])
def get_chat_history(
    assistant_id: str,
    db: Session = Depends(get_db),
):
    """Retrieve the full chat history for a specific assistant."""
    assistant = db.query(Assistant).filter(Assistant.id == assistant_id).first()
    if not assistant:
        raise HTTPException(status_code=404, detail="Asistente no encontrado")

    messages = (
        db.query(ChatMessage)
        .filter(ChatMessage.assistant_id == assistant_id)
        .order_by(ChatMessage.timestamp.asc())
        .all()
    )
    return messages


@app.delete("/assistants/{assistant_id}/history", status_code=204)
def clear_chat_history(
    assistant_id: str,
    db: Session = Depends(get_db),
):
    """Clear all chat history for a specific assistant."""
    assistant = db.query(Assistant).filter(Assistant.id == assistant_id).first()
    if not assistant:
        raise HTTPException(status_code=404, detail="Asistente no encontrado")

    db.query(ChatMessage).filter(ChatMessage.assistant_id == assistant_id).delete()
    db.commit()
    logger.info(f"Cleared chat history for assistant {assistant_id}")


# =========================================================================
# HEALTH CHECK
# =========================================================================

@app.get("/health")
def health_check():
    return {"status": "ok", "service": "RAG Assistants API"}
