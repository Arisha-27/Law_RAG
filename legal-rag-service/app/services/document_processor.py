"""
Document processing service for extracting text from various file formats
"""
import os
import PyPDF2
import docx
from typing import List, Dict, Tuple
import logging
import re

logger = logging.getLogger(__name__)


class DocumentProcessor:
    """Process and extract text from legal documents"""
    
    def __init__(self):
        self.supported_formats = ['.pdf', '.docx', '.txt', '.doc']
    
    def extract_text(self, file_path: str) -> Tuple[str, Dict]:
        """
        Extract text from document based on file type
        
        Returns:
            Tuple of (text_content, metadata)
        """
        _, ext = os.path.splitext(file_path)
        ext = ext.lower()
        
        if ext == '.pdf':
            return self._extract_from_pdf(file_path)
        elif ext == '.docx':
            return self._extract_from_docx(file_path)
        elif ext == '.txt':
            return self._extract_from_txt(file_path)
        else:
            raise ValueError(f"Unsupported file format: {ext}")
    
    def _extract_from_pdf(self, file_path: str) -> Tuple[str, Dict]:
        """Extract text from PDF"""
        text_content = []
        metadata = {
            'num_pages': 0,
            'has_images': False,
            'format': 'pdf'
        }
        
        try:
            with open(file_path, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)
                metadata['num_pages'] = len(pdf_reader.pages)
                
                for page_num, page in enumerate(pdf_reader.pages):
                    text = page.extract_text()
                    if text.strip():
                        text_content.append(text)
                
                # Extract PDF metadata if available
                if pdf_reader.metadata:
                    metadata['title'] = pdf_reader.metadata.get('/Title', '')
                    metadata['author'] = pdf_reader.metadata.get('/Author', '')
                    metadata['subject'] = pdf_reader.metadata.get('/Subject', '')
                    metadata['creator'] = pdf_reader.metadata.get('/Creator', '')
        
        except Exception as e:
            logger.error(f"Error extracting text from PDF {file_path}: {e}")
            raise
        
        return '\n\n'.join(text_content), metadata
    
    def _extract_from_docx(self, file_path: str) -> Tuple[str, Dict]:
        """Extract text from DOCX"""
        text_content = []
        metadata = {
            'num_paragraphs': 0,
            'format': 'docx'
        }
        
        try:
            doc = docx.Document(file_path)
            
            for para in doc.paragraphs:
                if para.text.strip():
                    text_content.append(para.text)
            
            metadata['num_paragraphs'] = len(doc.paragraphs)
            
            # Extract core properties
            core_props = doc.core_properties
            metadata['title'] = core_props.title or ''
            metadata['author'] = core_props.author or ''
            metadata['subject'] = core_props.subject or ''
            metadata['created'] = core_props.created
            metadata['modified'] = core_props.modified
        
        except Exception as e:
            logger.error(f"Error extracting text from DOCX {file_path}: {e}")
            raise
        
        return '\n\n'.join(text_content), metadata
    
    def _extract_from_txt(self, file_path: str) -> Tuple[str, Dict]:
        """Extract text from TXT"""
        metadata = {'format': 'txt'}
        
        try:
            with open(file_path, 'r', encoding='utf-8') as file:
                text = file.read()
            
            metadata['num_lines'] = len(text.split('\n'))
            metadata['num_characters'] = len(text)
        
        except UnicodeDecodeError:
            # Try different encoding
            with open(file_path, 'r', encoding='latin-1') as file:
                text = file.read()
        except Exception as e:
            logger.error(f"Error extracting text from TXT {file_path}: {e}")
            raise
        
        return text, metadata
    
    def clean_text(self, text: str) -> str:
        """Clean and normalize extracted text"""
        # Remove excessive whitespace
        text = re.sub(r'\s+', ' ', text)
        
        # Remove page numbers (common patterns)
        text = re.sub(r'\n\s*\d+\s*\n', '\n', text)
        
        # Remove multiple blank lines
        text = re.sub(r'\n{3,}', '\n\n', text)
        
        # Strip leading/trailing whitespace
        text = text.strip()
        
        return text
    
    def extract_legal_metadata(self, text: str) -> Dict:
        """
        Extract legal-specific metadata from text
        This is a basic implementation - can be enhanced with NER models
        """
        metadata = {}
        
        # Look for case citations (basic pattern)
        citations = re.findall(r'\d+\s+[A-Z][a-z\.]+\s+\d+', text[:2000])
        if citations:
            metadata['citations'] = citations[:5]  # First 5 citations
        
        # Look for dates
        dates = re.findall(r'\b\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b', text[:2000])
        if dates:
            metadata['dates'] = dates[:3]
        
        # Look for party names (appears before "v." or "vs.")
        parties = re.findall(r'([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)\s+v[s]?\.\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)', text[:2000])
        if parties:
            metadata['parties'] = [{'plaintiff': p[0], 'defendant': p[1]} for p in parties[:3]]
        
        return metadata
    
    def is_supported(self, filename: str) -> bool:
        """Check if file format is supported"""
        _, ext = os.path.splitext(filename)
        return ext.lower() in self.supported_formats
