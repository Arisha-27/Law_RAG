"""
Query endpoints for RAG
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
import logging
from datetime import datetime

from app.db.session import get_db
from app.models.database import User, Query, QuerySource
from app.models.schemas import QueryRequest, QueryResponse, QueryFeedback
from app.core.security import verify_api_key
from app.services.rag import RAGService

logger = logging.getLogger(__name__)
router = APIRouter()

# Initialize RAG service
rag_service = RAGService()


@router.post("/", response_model=QueryResponse)
async def query_documents(
    request: QueryRequest,
    current_user: User = Depends(verify_api_key),
    db: Session = Depends(get_db)
):
    """
    Query the RAG system
    
    - Retrieves relevant document chunks
    - Generates an answer using LLM
    - Returns answer with source citations
    """
    try:
        # Execute RAG query
        result = rag_service.query(
            query_text=request.query,
            top_k=request.top_k,
            filters=request.filters,
            include_sources=request.include_sources
        )
        
        # Save query to database
        db_query = Query(
            user_id=current_user.id,
            query_text=request.query,
            response_text=result['answer'],
            num_chunks_retrieved=result['num_sources'],
            retrieval_time_ms=result['retrieval_time_ms'],
            generation_time_ms=result['generation_time_ms'],
            total_time_ms=result['total_time_ms']
        )
        
        if result['sources']:
            avg_score = sum(s['similarity_score'] for s in result['sources']) / len(result['sources'])
            db_query.avg_similarity_score = avg_score
        
        db.add(db_query)
        db.commit()
        db.refresh(db_query)
        
        # Save sources
        for rank, source in enumerate(result['sources']):
            query_source = QuerySource(
                query_id=db_query.id,
                document_id=source['document_id'],
                similarity_score=source['similarity_score'],
                rank=rank
            )
            db.add(query_source)
        
        db.commit()
        
        logger.info(f"Query {db_query.id} completed for user {current_user.id}")
        
        return result
    
    except Exception as e:
        logger.error(f"Error processing query: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error processing query: {str(e)}"
        )


@router.post("/{query_id}/feedback", status_code=status.HTTP_204_NO_CONTENT)
async def submit_feedback(
    query_id: int,
    feedback: QueryFeedback,
    current_user: User = Depends(verify_api_key),
    db: Session = Depends(get_db)
):
    """Submit feedback for a query"""
    query = db.query(Query).filter(
        Query.id == query_id,
        Query.user_id == current_user.id
    ).first()
    
    if not query:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Query not found"
        )
    
    query.feedback_rating = feedback.rating
    query.feedback_comment = feedback.comment
    db.commit()
    
    logger.info(f"Feedback submitted for query {query_id}: {feedback.rating} stars")


@router.get("/history")
async def get_query_history(
    skip: int = 0,
    limit: int = 50,
    current_user: User = Depends(verify_api_key),
    db: Session = Depends(get_db)
):
    """Get query history for current user"""
    queries = db.query(Query).filter(
        Query.user_id == current_user.id
    ).order_by(Query.created_at.desc()).offset(skip).limit(limit).all()
    
    return {
        "queries": [
            {
                "id": q.id,
                "query_text": q.query_text,
                "response_text": q.response_text[:200] + "..." if len(q.response_text) > 200 else q.response_text,
                "created_at": q.created_at,
                "total_time_ms": q.total_time_ms,
                "feedback_rating": q.feedback_rating
            }
            for q in queries
        ],
        "total": db.query(Query).filter(Query.user_id == current_user.id).count()
    }
