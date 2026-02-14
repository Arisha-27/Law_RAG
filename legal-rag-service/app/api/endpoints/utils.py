"""
Utility endpoints - health check, search, etc.
"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from datetime import datetime
import logging

from app.db.session import get_db, check_db_connection
from app.models.schemas import HealthResponse, SearchRequest, SearchResponse
from app.core.security import verify_api_key
from app.models.database import User
from app.services.rag import RAGService
from app.core.config import settings

logger = logging.getLogger(__name__)
router = APIRouter()

rag_service = RAGService()


@router.get("/health", response_model=HealthResponse)
async def health_check(db: Session = Depends(get_db)):
    """Check system health"""
    # Check database
    db_status = "healthy" if check_db_connection() else "unhealthy"
    
    # Check vector database
    rag_health = rag_service.health_check()
    vector_db_status = "healthy" if rag_health['vector_db'] else "unhealthy"
    
    # Check LLM
    llm_status = "healthy" if rag_health['llm_service'] else "unhealthy"
    
    overall_status = "healthy" if all([
        db_status == "healthy",
        vector_db_status == "healthy",
        llm_status == "healthy"
    ]) else "degraded"
    
    return {
        "status": overall_status,
        "version": settings.APP_VERSION,
        "timestamp": datetime.utcnow(),
        "database": db_status,
        "vector_db": vector_db_status,
        "llm": llm_status
    }


@router.post("/search", response_model=SearchResponse)
async def search_documents(
    request: SearchRequest,
    current_user: User = Depends(verify_api_key),
    db: Session = Depends(get_db)
):
    """
    Search for relevant document chunks without generation
    
    - Returns matching chunks with similarity scores
    - Supports filtering by document type, jurisdiction, date range
    """
    # Build filters
    filters = {}
    
    if request.document_types:
        filters['document_type'] = {"$in": [dt.value for dt in request.document_types]}
    
    if request.jurisdictions:
        filters['jurisdiction'] = {"$in": request.jurisdictions}
    
    # Perform search
    results = rag_service.search(
        query_text=request.query,
        top_k=request.top_k or 10,
        filters=filters if filters else None
    )
    
    # Format results
    search_results = [
        {
            "chunk_id": r['chunk_id'],
            "document_id": r['document_id'],
            "document_title": r['document_title'],
            "chunk_text": r['text'],
            "similarity_score": r['similarity_score'],
            "metadata": {
                "page_number": r.get('page_number'),
                "section_title": r.get('section_title'),
                "chunk_index": r.get('chunk_index')
            }
        }
        for r in results
    ]
    
    return {
        "results": search_results,
        "total": len(search_results),
        "query": request.query
    }
