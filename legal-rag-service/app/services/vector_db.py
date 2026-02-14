"""
Vector database service using ChromaDB
"""
import chromadb
from chromadb.config import Settings as ChromaSettings
from typing import List, Dict, Optional, Any
import logging
import uuid
from app.core.config import settings

logger = logging.getLogger(__name__)


class VectorDatabase:
    """ChromaDB vector database interface"""
    
    def __init__(self):
        # Initialize ChromaDB client
        self.client = chromadb.Client(
            ChromaSettings(
                chroma_db_impl="duckdb+parquet",
                persist_directory=settings.CHROMA_PERSIST_DIRECTORY,
                anonymized_telemetry=False
            )
        )
        
        # Get or create collection
        self.collection = self.client.get_or_create_collection(
            name=settings.CHROMA_COLLECTION_NAME,
            metadata={"description": "Legal documents embeddings"}
        )
        
        logger.info(f"Vector database initialized. Collection: {settings.CHROMA_COLLECTION_NAME}")
    
    def add_documents(
        self,
        embeddings: List[List[float]],
        documents: List[str],
        metadatas: List[Dict[str, Any]],
        ids: Optional[List[str]] = None
    ) -> List[str]:
        """
        Add documents with embeddings to the vector database
        
        Args:
            embeddings: List of embedding vectors
            documents: List of document texts
            metadatas: List of metadata dicts
            ids: Optional list of IDs (generated if not provided)
            
        Returns:
            List of document IDs
        """
        try:
            # Generate IDs if not provided
            if ids is None:
                ids = [str(uuid.uuid4()) for _ in range(len(documents))]
            
            # Add to collection
            self.collection.add(
                embeddings=embeddings,
                documents=documents,
                metadatas=metadatas,
                ids=ids
            )
            
            logger.info(f"Added {len(documents)} documents to vector database")
            return ids
        
        except Exception as e:
            logger.error(f"Error adding documents to vector database: {e}")
            raise
    
    def query(
        self,
        query_embeddings: List[List[float]],
        n_results: int = 5,
        where: Optional[Dict[str, Any]] = None,
        where_document: Optional[Dict[str, Any]] = None
    ) -> Dict:
        """
        Query the vector database
        
        Args:
            query_embeddings: List of query embedding vectors
            n_results: Number of results to return per query
            where: Metadata filters
            where_document: Document content filters
            
        Returns:
            Query results
        """
        try:
            results = self.collection.query(
                query_embeddings=query_embeddings,
                n_results=n_results,
                where=where,
                where_document=where_document,
                include=['documents', 'metadatas', 'distances']
            )
            
            return results
        
        except Exception as e:
            logger.error(f"Error querying vector database: {e}")
            raise
    
    def get_by_ids(self, ids: List[str]) -> Dict:
        """Get documents by IDs"""
        try:
            return self.collection.get(
                ids=ids,
                include=['documents', 'metadatas', 'embeddings']
            )
        except Exception as e:
            logger.error(f"Error getting documents by IDs: {e}")
            raise
    
    def delete(self, ids: List[str]) -> None:
        """Delete documents by IDs"""
        try:
            self.collection.delete(ids=ids)
            logger.info(f"Deleted {len(ids)} documents from vector database")
        except Exception as e:
            logger.error(f"Error deleting documents: {e}")
            raise
    
    def delete_by_metadata(self, where: Dict[str, Any]) -> None:
        """Delete documents matching metadata filter"""
        try:
            self.collection.delete(where=where)
            logger.info(f"Deleted documents matching filter: {where}")
        except Exception as e:
            logger.error(f"Error deleting documents by metadata: {e}")
            raise
    
    def update(
        self,
        ids: List[str],
        embeddings: Optional[List[List[float]]] = None,
        documents: Optional[List[str]] = None,
        metadatas: Optional[List[Dict[str, Any]]] = None
    ) -> None:
        """Update existing documents"""
        try:
            self.collection.update(
                ids=ids,
                embeddings=embeddings,
                documents=documents,
                metadatas=metadatas
            )
            logger.info(f"Updated {len(ids)} documents")
        except Exception as e:
            logger.error(f"Error updating documents: {e}")
            raise
    
    def count(self) -> int:
        """Get total number of documents in collection"""
        return self.collection.count()
    
    def peek(self, limit: int = 10) -> Dict:
        """Peek at first N documents"""
        return self.collection.peek(limit=limit)
    
    def reset(self) -> None:
        """Delete all documents from collection"""
        try:
            # Delete the collection and recreate it
            self.client.delete_collection(name=settings.CHROMA_COLLECTION_NAME)
            self.collection = self.client.get_or_create_collection(
                name=settings.CHROMA_COLLECTION_NAME,
                metadata={"description": "Legal documents embeddings"}
            )
            logger.info("Vector database collection reset")
        except Exception as e:
            logger.error(f"Error resetting collection: {e}")
            raise
    
    def persist(self) -> None:
        """Persist the database (for ChromaDB with persistence enabled)"""
        try:
            # ChromaDB auto-persists with duckdb+parquet
            logger.info("Vector database persisted")
        except Exception as e:
            logger.error(f"Error persisting database: {e}")
            raise
    
    def health_check(self) -> bool:
        """Check if vector database is healthy"""
        try:
            self.collection.count()
            return True
        except Exception as e:
            logger.error(f"Vector database health check failed: {e}")
            return False
