"""
Text chunking service for splitting documents into meaningful chunks
"""
from typing import List, Dict
import re
import logging
from app.core.config import settings

logger = logging.getLogger(__name__)


class TextChunker:
    """Split text into chunks for embedding"""
    
    def __init__(
        self,
        chunk_size: int = None,
        chunk_overlap: int = None
    ):
        self.chunk_size = chunk_size or settings.CHUNK_SIZE
        self.chunk_overlap = chunk_overlap or settings.CHUNK_OVERLAP
    
    def chunk_text(self, text: str, metadata: Dict = None) -> List[Dict]:
        """
        Split text into chunks with metadata
        
        Returns:
            List of dicts with 'text' and 'metadata' keys
        """
        # Try semantic chunking first (by sections/paragraphs)
        if self._has_clear_sections(text):
            chunks = self._chunk_by_sections(text)
        else:
            # Fall back to sliding window chunking
            chunks = self._chunk_by_sliding_window(text)
        
        # Add metadata to each chunk
        enriched_chunks = []
        for i, chunk in enumerate(chunks):
            chunk_dict = {
                'text': chunk['text'],
                'metadata': {
                    'chunk_index': i,
                    'total_chunks': len(chunks),
                    **(chunk.get('metadata', {})),
                    **(metadata or {})
                }
            }
            enriched_chunks.append(chunk_dict)
        
        return enriched_chunks
    
    def _has_clear_sections(self, text: str) -> bool:
        """Check if document has clear section markers"""
        # Look for common legal document section patterns
        section_patterns = [
            r'\n\s*[IVXLCDM]+\.\s+',  # Roman numerals
            r'\n\s*\d+\.\s+[A-Z]',      # Numbered sections with caps
            r'\n\s*ARTICLE\s+[IVXLCDM]+',  # Articles
            r'\n\s*Section\s+\d+',      # Section markers
        ]
        
        for pattern in section_patterns:
            if len(re.findall(pattern, text[:2000])) >= 3:
                return True
        return False
    
    def _chunk_by_sections(self, text: str) -> List[Dict]:
        """Chunk by document sections"""
        chunks = []
        
        # Split by section markers
        section_pattern = r'(\n\s*(?:[IVXLCDM]+\.|ARTICLE\s+[IVXLCDM]+|Section\s+\d+|\d+\.\s+[A-Z]).*?\n)'
        sections = re.split(section_pattern, text)
        
        current_chunk = ""
        current_section = None
        
        for i, section in enumerate(sections):
            if not section.strip():
                continue
            
            # Check if this is a section header
            if re.match(section_pattern, section):
                current_section = section.strip()
            
            # Add to current chunk
            if len(current_chunk) + len(section) < self.chunk_size:
                current_chunk += section
            else:
                # Save current chunk if not empty
                if current_chunk.strip():
                    chunks.append({
                        'text': current_chunk.strip(),
                        'metadata': {'section_title': current_section}
                    })
                
                # Start new chunk
                current_chunk = section
        
        # Add final chunk
        if current_chunk.strip():
            chunks.append({
                'text': current_chunk.strip(),
                'metadata': {'section_title': current_section}
            })
        
        return chunks
    
    def _chunk_by_sliding_window(self, text: str) -> List[Dict]:
        """Chunk by sliding window with overlap"""
        chunks = []
        
        # Split into sentences first for better boundaries
        sentences = self._split_into_sentences(text)
        
        current_chunk = []
        current_length = 0
        
        for sentence in sentences:
            sentence_length = len(sentence)
            
            # If single sentence exceeds chunk size, split it
            if sentence_length > self.chunk_size:
                # Save current chunk if not empty
                if current_chunk:
                    chunks.append({
                        'text': ' '.join(current_chunk),
                        'metadata': {}
                    })
                    current_chunk = []
                    current_length = 0
                
                # Split long sentence by character limit
                for i in range(0, len(sentence), self.chunk_size):
                    chunks.append({
                        'text': sentence[i:i + self.chunk_size],
                        'metadata': {}
                    })
                continue
            
            # Add sentence to current chunk
            if current_length + sentence_length <= self.chunk_size:
                current_chunk.append(sentence)
                current_length += sentence_length
            else:
                # Save current chunk
                chunks.append({
                    'text': ' '.join(current_chunk),
                    'metadata': {}
                })
                
                # Calculate overlap
                overlap_sentences = []
                overlap_length = 0
                
                for s in reversed(current_chunk):
                    if overlap_length + len(s) <= self.chunk_overlap:
                        overlap_sentences.insert(0, s)
                        overlap_length += len(s)
                    else:
                        break
                
                # Start new chunk with overlap
                current_chunk = overlap_sentences + [sentence]
                current_length = overlap_length + sentence_length
        
        # Add final chunk
        if current_chunk:
            chunks.append({
                'text': ' '.join(current_chunk),
                'metadata': {}
            })
        
        return chunks
    
    def _split_into_sentences(self, text: str) -> List[str]:
        """Split text into sentences"""
        # Handle common abbreviations that shouldn't split sentences
        text = re.sub(r'\b(Mr|Mrs|Ms|Dr|Prof|Sr|Jr|vs|v)\.', r'\1<PERIOD>', text)
        
        # Split on sentence boundaries
        sentences = re.split(r'(?<=[.!?])\s+(?=[A-Z])', text)
        
        # Restore periods
        sentences = [s.replace('<PERIOD>', '.') for s in sentences]
        
        return [s.strip() for s in sentences if s.strip()]
    
    def estimate_tokens(self, text: str) -> int:
        """Rough estimate of token count (1 token ≈ 4 chars)"""
        return len(text) // 4
