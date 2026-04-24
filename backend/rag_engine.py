"""
rag_engine.py - RAG engine using LangChain and ChromaDB.

CRITICAL: All vector operations are filtered by assistant_id metadata
to guarantee strict multitenancy isolation between assistants.

Provider: Azure OpenAI Service.
"""

import os
import json
import logging
from pathlib import Path
from typing import BinaryIO

from dotenv import load_dotenv
from langchain_openai import AzureOpenAIEmbeddings, AzureChatOpenAI
from langchain_chroma import Chroma
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.messages import HumanMessage, SystemMessage, AIMessage
from langchain_core.documents import Document
from langchain_community.document_loaders import PyPDFLoader, TextLoader

logger = logging.getLogger(__name__)

# --- Load .env with absolute path so it works regardless of cwd ---
_env_path = Path(__file__).parent / ".env"
load_dotenv(dotenv_path=_env_path, override=True)

# --- Configuration (Azure OpenAI) ---
# NOTE: These are read lazily via os.getenv() inside functions to avoid
# the import-order problem (values read after load_dotenv above).
CHROMA_PERSIST_DIR = os.getenv("CHROMA_PERSIST_DIR", "./chroma_db")
AZURE_OPENAI_API_KEY = os.getenv("AZURE_OPENAI_API_KEY", "")
AZURE_OPENAI_ENDPOINT = os.getenv("AZURE_OPENAI_ENDPOINT", "")
AZURE_OPENAI_API_VERSION = os.getenv("AZURE_OPENAI_API_VERSION", "2024-12-01-preview")
AZURE_CHAT_DEPLOYMENT = os.getenv("AZURE_OPENAI_CHAT_DEPLOYMENT_NAME", "")
AZURE_EMBEDDING_DEPLOYMENT = os.getenv("AZURE_OPENAI_EMBEDDING_DEPLOYMENT_NAME", "")
CHUNK_SIZE = 1000
CHUNK_OVERLAP = 200
TOP_K = 5

# --- Singleton Chroma client ---
_vectorstore: Chroma | None = None


def _get_embeddings() -> AzureOpenAIEmbeddings:
    """Returns the Azure OpenAI embedding function."""
    return AzureOpenAIEmbeddings(
        azure_deployment=AZURE_EMBEDDING_DEPLOYMENT,
        azure_endpoint=AZURE_OPENAI_ENDPOINT,
        api_key=AZURE_OPENAI_API_KEY,
        api_version=AZURE_OPENAI_API_VERSION,
    )


def get_vectorstore() -> Chroma:
    """
    Returns a singleton ChromaDB vectorstore instance with local persistence.
    All assistants share the same collection but are isolated via metadata filters.
    """
    global _vectorstore
    if _vectorstore is None:
        _vectorstore = Chroma(
            collection_name="rag_assistants",
            embedding_function=_get_embeddings(),
            persist_directory=CHROMA_PERSIST_DIR,
        )
        logger.info(f"ChromaDB initialized at {CHROMA_PERSIST_DIR}")
    return _vectorstore


def _get_llm() -> AzureChatOpenAI:
    """Returns an AzureChatOpenAI instance for the configured deployment."""
    return AzureChatOpenAI(
        azure_deployment=AZURE_CHAT_DEPLOYMENT,
        azure_endpoint=AZURE_OPENAI_ENDPOINT,
        api_key=AZURE_OPENAI_API_KEY,
        api_version=AZURE_OPENAI_API_VERSION,
        temperature=0.3,
        max_tokens=2048,
    )


# =========================================================================
# DOCUMENT INGESTION
# =========================================================================

def process_and_store_file(
    file_path: str,
    file_name: str,
    assistant_id: str,
) -> int:
    """
    Processes a PDF or TXT file, splits it into chunks, and stores
    the embeddings in ChromaDB with the assistant_id metadata.

    Args:
        file_path: Temporary path to the uploaded file.
        file_name: Original filename for source tracking.
        assistant_id: UUID of the assistant that owns these documents.

    Returns:
        Number of chunks created and stored.
    """
    # 1. Load documents based on file type
    ext = os.path.splitext(file_name)[1].lower()
    if ext == ".pdf":
        loader = PyPDFLoader(file_path)
    elif ext == ".txt":
        loader = TextLoader(file_path, encoding="utf-8")
    else:
        raise ValueError(f"Unsupported file type: {ext}. Only PDF and TXT are accepted.")

    raw_docs = loader.load()

    # 2. Split into chunks
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP,
        separators=["\n\n", "\n", ". ", " ", ""],
    )
    chunks = splitter.split_documents(raw_docs)

    # 3. Inject mandatory metadata for multitenancy isolation
    for chunk in chunks:
        chunk.metadata["assistant_id"] = str(assistant_id)
        chunk.metadata["source"] = file_name

    # 4. Store in ChromaDB
    vectorstore = get_vectorstore()
    vectorstore.add_documents(chunks)

    logger.info(
        f"Stored {len(chunks)} chunks for assistant {assistant_id} "
        f"from file '{file_name}'"
    )
    return len(chunks)


# =========================================================================
# RAG QUERY ENGINE
# =========================================================================

def _build_system_prompt(custom_prompt: str) -> str:
    """
    Builds the full system prompt combining the custom assistant instructions
    with the RAG behavioral rules.
    """
    base_rules = """
REGLAS OBLIGATORIAS:
1. Responde ÚNICAMENTE basándote en el contexto proporcionado a continuación.
2. Si la información no está en el contexto, responde exactamente: "Lo siento, no encuentro esa información en mis documentos."
3. Al final de tu respuesta, SIEMPRE incluye las fuentes en el formato:
   **Fuentes:** [nombre_archivo1], [nombre_archivo2]
4. Sé claro, conciso y profesional en tus respuestas.
5. Responde en el mismo idioma en que te hacen la pregunta.
"""
    if custom_prompt:
        return f"{custom_prompt}\n\n{base_rules}"
    return f"Eres un asistente virtual útil y preciso.\n\n{base_rules}"


def query_rag(
    assistant_id: str,
    user_message: str,
    system_prompt: str,
    chat_history: list[dict],
) -> dict:
    """
    Executes a RAG query with strict assistant isolation.

    CRITICAL: The `where` filter ensures that ONLY documents belonging
    to this specific assistant are retrieved from ChromaDB.

    Args:
        assistant_id: UUID of the assistant to query.
        user_message: The user's current question.
        system_prompt: Custom system prompt for this assistant.
        chat_history: List of prior messages [{"role": "user"|"bot", "content": "..."}].

    Returns:
        dict with "answer" (str) and "sources" (list[str]).
    """
    vectorstore = get_vectorstore()

    # --- CRITICAL: Filtered retrieval for multitenancy isolation ---
    retriever = vectorstore.as_retriever(
        search_type="similarity",
        search_kwargs={
            "k": TOP_K,
            "filter": {"assistant_id": str(assistant_id)},
        },
    )

    # 1. Retrieve relevant documents
    relevant_docs = retriever.invoke(user_message)

    # 2. Extract sources
    sources = list({doc.metadata.get("source", "unknown") for doc in relevant_docs})

    # 3. Build context from retrieved documents
    if relevant_docs:
        context_text = "\n\n---\n\n".join(
            f"[Fuente: {doc.metadata.get('source', 'unknown')}]\n{doc.page_content}"
            for doc in relevant_docs
        )
    else:
        context_text = "No se encontraron documentos relevantes."

    # 4. Build the message chain for the LLM
    full_system = _build_system_prompt(system_prompt)

    messages = [SystemMessage(content=full_system)]

    # Add chat history (last 10 exchanges to keep context window manageable)
    for msg in chat_history[-20:]:
        if msg["role"] == "user":
            messages.append(HumanMessage(content=msg["content"]))
        else:
            messages.append(AIMessage(content=msg["content"]))

    # Add current question with context
    user_prompt = f"""CONTEXTO RECUPERADO DE LOS DOCUMENTOS:
{context_text}

PREGUNTA DEL USUARIO:
{user_message}"""

    messages.append(HumanMessage(content=user_prompt))

    # 5. Query the LLM
    llm = _get_llm()
    response = llm.invoke(messages)

    return {
        "answer": response.content,
        "sources": sources,
    }


# =========================================================================
# UTILITY: Delete assistant documents from ChromaDB
# =========================================================================

def delete_assistant_documents(assistant_id: str) -> int:
    """
    Removes all documents belonging to an assistant from ChromaDB.
    Used when deleting an assistant to clean up vector data.
    """
    vectorstore = get_vectorstore()
    collection = vectorstore._collection

    # Get all document IDs for this assistant
    results = collection.get(
        where={"assistant_id": str(assistant_id)},
    )

    if results and results["ids"]:
        collection.delete(ids=results["ids"])
        logger.info(f"Deleted {len(results['ids'])} chunks for assistant {assistant_id}")
        return len(results["ids"])

    return 0
