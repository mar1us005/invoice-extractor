"""Extract and validate data from invoices (PDF or text), with rules or with a Claude model."""
from .service import extract_file, extract_text

__all__ = ["extract_file", "extract_text"]
__version__ = "1.0.0"
