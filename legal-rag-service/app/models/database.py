"""
Database models for Legal RAG Service
"""
from sqlalchemy import Column, Integer, String, DateTime, Text, Float, Boolean, JSON, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from datetime import datetime

Base = declarative_base()


class User(Base):
    """User model for authentication"""
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True, nullable=False)
    username = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    is_active = Column(Boolean, default=True)
    is_superuser = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    documents = relationship("Document", back_populates="owner")
    queries = relationship("Query", back_populates="user")


class Document(Base):
    """Document model for storing uploaded legal documents"""
    __tablename__ = "documents"
    
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, nullable=False)
    filename = Column(String, nullable=False)
    file_path = Column(String, nullable=False)
    file_size = Column(Integer)
    file_type = Column(String)
    
    # Document metadata
    document_type = Column(String)  # contract, case_law, regulation, etc.
    jurisdiction = Column(String)
    date_created = Column(DateTime)
    parties = Column(JSON)  # List of parties involved
    
    # Processing status
    status = Column(String, default="pending")  # pending, processing, completed, failed
    num_chunks = Column(Integer, default=0)
    
    # Ownership
    owner_id = Column(Integer, ForeignKey("users.id"))
    
    # Timestamps
    uploaded_at = Column(DateTime, default=datetime.utcnow)
    processed_at = Column(DateTime)
    
    # Relationships
    owner = relationship("User", back_populates="documents")
    chunks = relationship("DocumentChunk", back_populates="document", cascade="all, delete-orphan")


class DocumentChunk(Base):
    """Document chunks with embeddings"""
    __tablename__ = "document_chunks"
    
    id = Column(Integer, primary_key=True, index=True)
    document_id = Column(Integer, ForeignKey("documents.id"), nullable=False)
    
    # Chunk content
    chunk_text = Column(Text, nullable=False)
    chunk_index = Column(Integer)
    
    # Chunk metadata
    page_number = Column(Integer)
    section_title = Column(String)
    
    # Vector ID in ChromaDB
    vector_id = Column(String, unique=True, index=True)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    document = relationship("Document", back_populates="chunks")


class Query(Base):
    """Query history and analytics"""
    __tablename__ = "queries"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    
    # Query details
    query_text = Column(Text, nullable=False)
    response_text = Column(Text)
    
    # Retrieval metadata
    num_chunks_retrieved = Column(Integer)
    avg_similarity_score = Column(Float)
    
    # Performance metrics
    retrieval_time_ms = Column(Float)
    generation_time_ms = Column(Float)
    total_time_ms = Column(Float)
    
    # User feedback
    feedback_rating = Column(Integer)  # 1-5 stars
    feedback_comment = Column(Text)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    user = relationship("User", back_populates="queries")
    sources = relationship("QuerySource", back_populates="query", cascade="all, delete-orphan")


class QuerySource(Base):
    """Sources used for a query response"""
    __tablename__ = "query_sources"
    
    id = Column(Integer, primary_key=True, index=True)
    query_id = Column(Integer, ForeignKey("queries.id"))
    
    # Source information
    document_id = Column(Integer, ForeignKey("documents.id"))
    chunk_id = Column(Integer, ForeignKey("document_chunks.id"))
    similarity_score = Column(Float)
    rank = Column(Integer)
    
    # Relationships
    query = relationship("Query", back_populates="sources")


class APIKey(Base):
    """API Keys for authentication"""
    __tablename__ = "api_keys"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    
    key = Column(String, unique=True, index=True, nullable=False)
    name = Column(String)
    is_active = Column(Boolean, default=True)
    
    # Usage tracking
    last_used_at = Column(DateTime)
    request_count = Column(Integer, default=0)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    expires_at = Column(DateTime)
