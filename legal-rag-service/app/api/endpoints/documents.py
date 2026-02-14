"""
Document management endpoints
"""
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, status
from sqlalchemy.orm import Session
from typing import List, Optional
import os
import shutil
from datetime import datetime
import logging

from app.db.session import get_db
from app.models.database import User, Document, DocumentChunk
from app.models.schemas import (
    DocumentResponse,
    DocumentListResponse,
    DocumentType,
    DocumentStatus
)
from app.core.security import verify_api_key
from app.core.config import settings
from app.services.document_processor import DocumentProcessor
from app.services.chunker import TextChunker
from app.services.rag import RAGService

logger = logging.getLogger(__name__)
router = APIRouter()

# Initialize services
doc_processor = DocumentProcessor()
chunker = TextChunker()
rag_service = RAGService()


@router.post("/upload", response_model=DocumentResponse, status_code=status.HTTP_201_CREATED)
async def upload_document(
    file: UploadFile = File(...),
    title: Optional[str] = Form(None),
    document_type: Optional[str] = Form(None),
    jurisdiction: Optional[str] = Form(None),
    current_user: User = Depends(verify_api_key),
    db: Session = Depends(get_db)
):
    """
    Upload a legal document for processing
    
    - Accepts PDF, DOCX, TXT files
    - Extracts text and generates embeddings
    - Stores in vector database for retrieval
    """
    try:
        # Validate file type
        file_ext = os.path.splitext(file.filename)[1].lower()
        if file_ext.replace('.', '') not in settings.ALLOWED_EXTENSIONS:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"File type not allowed. Allowed types: {', '.join(settings.ALLOWED_EXTENSIONS)}"
            )
        
        # Check file size
        file.file.seek(0, 2)  # Seek to end
        file_size = file.file.tell()
        file.file.seek(0)  # Reset to beginning
        
        if file_size > settings.MAX_FILE_SIZE:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"File too large. Maximum size: {settings.MAX_FILE_SIZE / 1024 / 1024}MB"
            )
        
        # Create document record
        doc = Document(
            title=title or file.filename,
            filename=file.filename,
            file_size=file_size,
            file_type=file_ext.replace('.', ''),
            document_type=document_type,
            jurisdiction=jurisdiction,
            status=DocumentStatus.PENDING,
            owner_id=current_user.id
        )
        
        db.add(doc)
        db.commit()
        db.refresh(doc)
        
        # Save file
        file_path = os.path.join(settings.UPLOAD_DIRECTORY, f"{doc.id}_{file.filename}")
        os.makedirs(settings.UPLOAD_DIRECTORY, exist_ok=True)
        
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        doc.file_path = file_path
        db.commit()
        
        # Process document asynchronously
        # For now, process synchronously (in production, use Celery task)
        try:
            doc.status = DocumentStatus.PROCESSING
            db.commit()
            
            # Extract text
            text, metadata = doc_processor.extract_text(file_path)
            text = doc_processor.clean_text(text)
            
            # Extract legal metadata
            legal_metadata = doc_processor.extract_legal_metadata(text)
            
            # Chunk text
            chunks = chunker.chunk_text(
                text,
                metadata={
                    'document_id': doc.id,
                    'document_title': doc.title
                }
            )
            
            # Add to vector database and get vector IDs
            vector_ids = rag_service.add_document(
                document_id=doc.id,
                document_title=doc.title,
                chunks=chunks
            )
            
            # Save chunks to database
            for i, (chunk, vector_id) in enumerate(zip(chunks, vector_ids)):
                db_chunk = DocumentChunk(
                    document_id=doc.id,
                    chunk_text=chunk['text'],
                    chunk_index=i,
                    page_number=chunk['metadata'].get('page_number'),
                    section_title=chunk['metadata'].get('section_title'),
                    vector_id=vector_id
                )
                db.add(db_chunk)
            
            # Update document status
            doc.status = DocumentStatus.COMPLETED
            doc.num_chunks = len(chunks)
            doc.processed_at = datetime.utcnow()
            db.commit()
            db.refresh(doc)
            
            logger.info(f"Document {doc.id} processed successfully. Created {len(chunks)} chunks.")
        
        except Exception as e:
            logger.error(f"Error processing document {doc.id}: {e}")
            doc.status = DocumentStatus.FAILED
            db.commit()
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Error processing document: {str(e)}"
            )
        
        return doc
    
    except Exception as e:
        logger.error(f"Error uploading document: {e}")
        raise


@router.get("/", response_model=DocumentListResponse)
def list_documents(
    skip: int = 0,
    limit: int = 100,
    document_type: Optional[str] = None,
    status: Optional[str] = None,
    current_user: User = Depends(verify_api_key),
    db: Session = Depends(get_db)
):
    """List all documents for the current user"""
    query = db.query(Document).filter(Document.owner_id == current_user.id)
    
    if document_type:
        query = query.filter(Document.document_type == document_type)
    
    if status:
        query = query.filter(Document.status == status)
    
    total = query.count()
    documents = query.offset(skip).limit(limit).all()
    
    return {
        "documents": documents,
        "total": total,
        "page": skip // limit + 1,
        "page_size": limit
    }


@router.get("/{document_id}", response_model=DocumentResponse)
def get_document(
    document_id: int,
    current_user: User = Depends(verify_api_key),
    db: Session = Depends(get_db)
):
    """Get a specific document"""
    doc = db.query(Document).filter(
        Document.id == document_id,
        Document.owner_id == current_user.id
    ).first()
    
    if not doc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found"
        )
    
    return doc


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_document(
    document_id: int,
    current_user: User = Depends(verify_api_key),
    db: Session = Depends(get_db)
):
    """Delete a document and its chunks"""
    doc = db.query(Document).filter(
        Document.id == document_id,
        Document.owner_id == current_user.id
    ).first()
    
    if not doc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found"
        )
    
    try:
        # Delete from vector database
        rag_service.delete_document(document_id)
        
        # Delete file
        if os.path.exists(doc.file_path):
            os.remove(doc.file_path)
        
        # Delete from database (chunks will be cascade deleted)
        db.delete(doc)
        db.commit()
        
        logger.info(f"Document {document_id} deleted successfully")
    
    except Exception as e:
        logger.error(f"Error deleting document {document_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error deleting document"
        )
