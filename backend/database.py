"""
database.py - SQLAlchemy models and database configuration.
Defines the Assistant and ChatMessage tables with SQLite persistence.
"""

import uuid
from datetime import datetime, timezone

from sqlalchemy import Column, String, Text, DateTime, ForeignKey, create_engine
from sqlalchemy.orm import declarative_base, sessionmaker, relationship

DATABASE_URL = "sqlite:///./rag_assistants.db"

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def generate_uuid() -> str:
    return str(uuid.uuid4())


class Assistant(Base):
    """Stores assistant configuration: name, system prompt, and description."""
    __tablename__ = "assistants"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    name = Column(String(255), nullable=False)
    system_prompt = Column(Text, nullable=True, default="")
    description = Column(Text, nullable=True, default="")
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    messages = relationship("ChatMessage", back_populates="assistant", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Assistant(id={self.id}, name={self.name})>"


class ChatMessage(Base):
    """Stores the chat history for each assistant."""
    __tablename__ = "chat_messages"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    assistant_id = Column(String(36), ForeignKey("assistants.id", ondelete="CASCADE"), nullable=False)
    role = Column(String(10), nullable=False)  # 'user' or 'bot'
    content = Column(Text, nullable=False)
    sources = Column(Text, nullable=True, default="")  # JSON-encoded list of source filenames
    timestamp = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    assistant = relationship("Assistant", back_populates="messages")

    def __repr__(self):
        return f"<ChatMessage(id={self.id}, role={self.role})>"


# --- Database initialization ---

def init_db():
    """Create all tables if they don't exist."""
    Base.metadata.create_all(bind=engine)


def get_db():
    """FastAPI dependency to get a database session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
