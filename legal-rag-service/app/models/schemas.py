"""
Pydantic schemas for request/response validation
"""
from pydantic import BaseModel, EmailStr, Field, validator
from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum


class DocumentType(str, Enum):
    CONTRACT = "contract"
    CASE_LAW = "case_law"
    REGULATION = "regulation"
    BRIEF = "brief"
    OPINION = "opinion"
    OTHER = "other"


class DocumentStatus(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


# User Schemas
class UserBase(BaseModel):
    email: EmailStr
    username: str


class UserCreate(UserBase):
    password: str


class UserResponse(UserBase):
    id: int
    is_active: bool
    is_superuser: bool
    created_at: datetime
    
    class Config:
        from_attributes = True


# Document Schemas
class DocumentUpload(BaseModel):
    title: str
    document_type: Optional[DocumentType] = DocumentType.OTHER
    jurisdiction: Optional[str] = None
    parties: Optional[List[str]] = None


class DocumentResponse(BaseModel):
    id: int
    title: str
    filename: str
    file_size: int
    file_type: str
    document_type: Optional[str]
    jurisdiction: Optional[str]
    status: str
    num_chunks: int
    uploaded_at: datetime
    processed_at: Optional[datetime]
    
    class Config:
        from_attributes = True


class DocumentListResponse(BaseModel):
    documents: List[DocumentResponse]
    total: int
    page: int
    page_size: int


# Query Schemas
class QueryRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=2000)
    top_k: Optional[int] = Field(5, ge=1, le=20)
    filters: Optional[Dict[str, Any]] = None
    include_sources: bool = True


class SourceReference(BaseModel):
    document_id: int
    document_title: str
    chunk_text: str
    similarity_score: float
    page_number: Optional[int]
    section_title: Optional[str]


class QueryResponse(BaseModel):
    query: str
    answer: str
    sources: List[SourceReference]
    retrieval_time_ms: float
    generation_time_ms: float
    total_time_ms: float


class QueryFeedback(BaseModel):
    rating: int = Field(..., ge=1, le=5)
    comment: Optional[str] = None


# Chunk Schemas
class ChunkMetadata(BaseModel):
    page_number: Optional[int]
    section_title: Optional[str]
    chunk_index: int


class DocumentChunkResponse(BaseModel):
    id: int
    chunk_text: str
    chunk_index: int
    page_number: Optional[int]
    section_title: Optional[str]
    
    class Config:
        from_attributes = True


# Search Schemas
class SearchRequest(BaseModel):
    query: str
    top_k: Optional[int] = 10
    document_types: Optional[List[DocumentType]] = None
    jurisdictions: Optional[List[str]] = None
    date_from: Optional[datetime] = None
    date_to: Optional[datetime] = None


class SearchResult(BaseModel):
    chunk_id: int
    document_id: int
    document_title: str
    chunk_text: str
    similarity_score: float
    metadata: ChunkMetadata


class SearchResponse(BaseModel):
    results: List[SearchResult]
    total: int
    query: str


# API Key Schemas
class APIKeyCreate(BaseModel):
    name: str


class APIKeyResponse(BaseModel):
    id: int
    name: str
    key: str
    created_at: datetime
    is_active: bool
    
    class Config:
        from_attributes = True


# Health Check
class HealthResponse(BaseModel):
    status: str
    version: str
    timestamp: datetime
    database: str
    vector_db: str
    llm: str
