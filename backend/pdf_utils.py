"""
PDF Processing Utility Module
Handles PDF text extraction using pdfplumber with proper error handling.
"""

import pdfplumber
import io


# Maximum file size (10MB)
MAX_FILE_SIZE = 10 * 1024 * 1024

# Allowed MIME types
ALLOWED_MIME_TYPES = ['application/pdf']


class PDFProcessingError(Exception):
    """Custom exception for PDF processing errors."""
    pass


def validate_pdf_file(file):
    """
    Validate the uploaded PDF file.

    Args:
        file: FileStorage object from Flask request

    Returns:
        tuple: (is_valid, error_message)
    """
    # Check if file exists
    if not file:
        return False, "No file provided"

    # Check filename
    if not file.filename:
        return False, "No filename provided"

    # Check file extension
    if not file.filename.lower().endswith('.pdf'):
        return False, "Invalid file type. Only PDF files are accepted"

    # Check if file is empty
    if file.content_length == 0:
        return False, "Empty file provided"

    # Check file size
    if file.content_length and file.content_length > MAX_FILE_SIZE:
        return False, f"File too large. Maximum size is {MAX_FILE_SIZE // (1024 * 1024)}MB"

    # Check MIME type
    if file.content_type not in ALLOWED_MIME_TYPES:
        return False, f"Invalid MIME type: {file.content_type}. Expected: application/pdf"

    return True, None


def extract_text_from_pdf(file):
    """
    Extract text from a PDF file using pdfplumber.

    Args:
        file: FileStorage object from Flask request

    Returns:
        str: Extracted text from the PDF

    Raises:
        PDFProcessingError: If text extraction fails
    """
    try:
        # Read file content into memory
        file_content = file.read()

        # Check if file is empty after reading
        if not file_content:
            raise PDFProcessingError("Empty PDF file provided")

        # Create a file-like object from bytes
        pdf_file = io.BytesIO(file_content)

        # Extract text from PDF
        text_content = []

        with pdfplumber.open(pdf_file) as pdf:
            # Check if PDF has pages
            if len(pdf.pages) == 0:
                raise PDFProcessingError("PDF file has no pages")

            # Extract text from each page
            for page_num, page in enumerate(pdf.pages, 1):
                page_text = page.extract_text()

                if page_text:
                    text_content.append(page_text)
                else:
                    # Some PDFs might have images instead of text
                    print(f"Warning: No text found on page {page_num}")

        # Join all text content
        full_text = '\n'.join(text_content)

        # Check if any text was extracted
        if not full_text.strip():
            raise PDFProcessingError(
                "Could not extract text from PDF. The file might be scanned or image-based")

        return full_text

    except pdfplumber.exceptions.PDFEncryption:
        raise PDFProcessingError("PDF is encrypted and cannot be processed")
    except pdfplumber.exceptions.PDFPassword:
        raise PDFProcessingError("PDF is password protected")
    except pdfplumber.exceptions.PDFStreamError:
        raise PDFProcessingError("Invalid or corrupted PDF file")
    except Exception as e:
        # Catch any other exceptions and wrap them
        raise PDFProcessingError(f"Error processing PDF: {str(e)}")


def validate_extracted_text(text):
    """
    Validate that extracted text meets minimum requirements.

    Args:
        text: Extracted text string

    Returns:
        tuple: (is_valid, error_message)
    """
    if not text:
        return False, "No text extracted from PDF"

    if len(text.strip()) < 50:
        return False, "Extracted text is too short (minimum 50 characters). The PDF might be empty or contain only images"

    return True, None
