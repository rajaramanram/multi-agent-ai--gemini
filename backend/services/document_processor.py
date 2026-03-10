import logging
import os
from typing import List, Dict, Any, Optional
from pathlib import Path

from langchain_community.document_loaders import PyPDFLoader, TextLoader, Docx2txtLoader
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_core.documents import Document

from services.vector_store import get_vector_store_service, VectorStoreService
from services.embedding_service import get_embedding_service, EmbeddingService

logger = logging.getLogger(__name__)

class DocumentProcessor:
    """Service for processing and indexing documents."""
    
    def __init__(
        self,
        vector_store: Optional[VectorStoreService] = None,
        embedding_service: Optional[EmbeddingService] = None,
        chunk_size: int = 1000,
        chunk_overlap: int = 200
    ):
        self.vector_store = vector_store or get_vector_store_service()
        self.embedding_service = embedding_service or get_embedding_service()
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            length_function=len,
        )

    async def process_file(
        self,
        file_path: str,
        metadata: Optional[Dict[str, Any]] = None,
        collection_name: str = "knowledge_base"
    ) -> List[str]:
        """
        Process a single file: load, split, embed, and index.
        
        Args:
            file_path: Absolute path to the file.
            metadata: Additional metadata to attach to the document chunks.
            collection_name: Target vector store collection.
            
        Returns:
            List of generated document IDs.
        """
        try:
            # 1. Load Document
            documents = self._load_document(file_path)
            if not documents:
                logger.warning(f"No content extracted from {file_path}")
                return []
            
            # 2. Add Metadata
            base_metadata = metadata or {}
            base_metadata["source"] = os.path.basename(file_path)
            base_metadata["file_path"] = file_path
            
            for doc in documents:
                doc.metadata.update(base_metadata)
            
            # 3. Split Text
            chunks = self.text_splitter.split_documents(documents)
            logger.info(f"Split {os.path.basename(file_path)} into {len(chunks)} chunks")
            if chunks:
                logger.info(f"First chunk content preview: {chunks[0].page_content[:200]}")
            else:
                logger.warning(f"No chunks created from {file_path}")
            
            # 4. Prepare for Vector Store
            docs_to_upload = [
                {
                    "text": chunk.page_content,
                    "metadata": chunk.metadata
                }
                for chunk in chunks
            ]
            
            # 5. Index
            ids = await self.vector_store.add_documents(
                documents=docs_to_upload,
                collection_name=collection_name
            )
            
            logger.info(f"Successfully indexed {len(ids)} chunks for {os.path.basename(file_path)}")
            return ids

        except Exception as e:
            logger.error(f"Failed to process file {file_path}: {e}")
            raise

    def _load_document(self, file_path: str) -> List[Document]:
        """Load document based on file extension."""
        ext = Path(file_path).suffix.lower()
        
        try:
            if ext == ".pdf":
                loader = PyPDFLoader(file_path)
                return loader.load()
            elif ext == ".txt":
                loader = TextLoader(file_path, encoding="utf-8")
                return loader.load()
            elif ext in [".docx", ".doc"]:
                loader = Docx2txtLoader(file_path)
                return loader.load()
            else:
                logger.warning(f"Unsupported file extension: {ext}")
                return []
        except Exception as e:
            logger.error(f"Error loading {file_path}: {e}")
            return []

# Singleton instance
_document_processor = None

def get_document_processor() -> DocumentProcessor:
    global _document_processor
    if _document_processor is None:
        _document_processor = DocumentProcessor()
    return _document_processor
