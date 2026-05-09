import filetype
from fastapi import HTTPException, UploadFile

def validate_file_size(file_bytes: bytes, max_size: int, file_name: str = ""):
    if len(file_bytes) > max_size:
        raise HTTPException(
            status_code=413,
            detail=f"File {file_name} size exceeds {max_size // (1024 * 1024)}MB limit."
        )

def validate_file_name_length(file_name: str, max_length: int = 255):
    if file_name and len(file_name) > max_length:
        raise HTTPException(
            status_code=400,
            detail=f"File name exceeds maximum length of {max_length} characters."
        )

def validate_content_type(file_bytes: bytes, declared_type: str, allowed_types: set):
    """
    Validate content type using both declared MIME type and magic bytes checking.
    """
    if declared_type not in allowed_types:
        raise HTTPException(
            status_code=400,
            detail=f"Declared file type '{declared_type}' not allowed."
        )

    # Magic bytes check for binary files (images, pdf, etc.)
    kind = filetype.guess(file_bytes)
    
    # Text/CSV files often don't have distinct magic bytes detected by filetype
    text_types = {"text/plain", "text/csv"}
    if declared_type in text_types:
        # Simple heuristic: text files shouldn't have many null bytes
        if b'\x00' in file_bytes[:1024]:
            raise HTTPException(
                status_code=400,
                detail="File content does not match text type (binary content detected)."
            )
        return

    # For other types, verify magic bytes
    if not kind:
        # Some allowed types might not be supported by filetype (like some XML/Office docs).
        # We allow them if they passed the declared type check but they are risky.
        # filetype handles Office Open XML (xlsx, docx) well.
        office_types = {"application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", "application/vnd.ms-excel"}
        if declared_type in office_types:
            return
            
        raise HTTPException(
            status_code=400,
            detail="Could not determine actual file type from content."
        )
    
    if kind.mime not in allowed_types:
        raise HTTPException(
            status_code=400,
            detail=f"Actual file content ({kind.mime}) does not match allowed types."
        )
