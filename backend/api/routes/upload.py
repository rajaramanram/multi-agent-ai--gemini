import logging
import os
import shutil
from typing import List
from uuid import uuid4

from fastapi import APIRouter, File, UploadFile, HTTPException, status, BackgroundTasks
from pydantic import BaseModel

from config.settings import settings
from services.document_processor import get_document_processor

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/upload", tags=["upload"])

# Ensure uploads directory exists
UPLOAD_DIR = os.path.join(os.getcwd(), "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)

class UploadResponse(BaseModel):
    """File upload response model."""
    id: str
    filename: str
    content_type: str
    size: int
    url: str
    processing_status: str  # "completed" or "failed"
    chunks_indexed: int = 0
    collection_name: str = "knowledge_base"

async def process_upload_background(file_path: str, filename: str):
    """Background task to process uploaded file."""
    try:
        processor = get_document_processor()
        await processor.process_file(file_path, metadata={"original_filename": filename})
    except Exception as e:
        logger.error(f"Background processing failed for {filename}: {e}")

@router.post("/", response_model=UploadResponse)
async def upload_file(
    file: UploadFile = File(...)
) -> UploadResponse:
    """Upload a file for processing or attachment.

    Args:
        file: The file to upload

    Returns:
        Metadata of the uploaded file with processing status
    """
    try:
        # Generate unique ID for the file
        file_id = str(uuid4())
        extension = os.path.splitext(file.filename)[1]
        stored_filename = f"{file_id}{extension}"
        file_path = os.path.join(UPLOAD_DIR, stored_filename)
        
        # Save file to disk
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
            
        # Get file size
        file_size = os.path.getsize(file_path)
            
        logger.info(f"File uploaded: {file.filename} (ID: {file_id}, Size: {file_size} bytes)")
        
        # Process document synchronously (embedding + vector store)
        processing_status = "completed"
        chunks_indexed = 0
        collection_name = "knowledge_base"
        
        try:
            processor = get_document_processor()
            document_ids = await processor.process_file(
                file_path, 
                metadata={"original_filename": file.filename},
                collection_name=collection_name
            )
            chunks_indexed = len(document_ids)
            logger.info(f"Successfully processed {file.filename}: {chunks_indexed} chunks indexed")
        except Exception as processing_error:
            logger.error(f"Document processing failed for {file.filename}: {processing_error}")
            processing_status = "failed"
            # Don't raise - still return the upload metadata but with failed status
        
        # Return metadata with processing status
        return UploadResponse(
            id=file_id,
            filename=file.filename,
            content_type=file.content_type,
            size=file_size,
            url=f"/api/v1/upload/{file_id}",
            processing_status=processing_status,
            chunks_indexed=chunks_indexed,
            collection_name=collection_name
        )
        
    except Exception as e:
        logger.error(f"File upload failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"File upload failed: {str(e)}"
        )

@router.get("/{file_id}")
async def get_file(file_id: str):
    """Retrieve an uploaded file.
    
    In a real app, this would return the file content or a signed URL.
    Implementation pending based on requirements.
    """
    # Find file with this ID
    for filename in os.listdir(UPLOAD_DIR):
        if filename.startswith(file_id):
            return {"id": file_id, "exists": True, "path": os.path.join(UPLOAD_DIR, filename)}
            
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="File not found"
    )
