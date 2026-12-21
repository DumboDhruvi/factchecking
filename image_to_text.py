"""Optional EasyOCR wrapper for extracting text from images."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Optional

try:
    import easyocr  # type: ignore
except ImportError:  # pragma: no cover - optional dependency
    easyocr = None

_READER_CACHE: Dict[tuple[str, ...], Any] = {}


def get_ocr_capabilities() -> Dict[str, Any]:
    """Report whether optional OCR dependencies are available."""
    return {
        "easyocr_available": easyocr is not None,
    }


def _get_reader(languages: List[str]):
    key = tuple(languages)
    if key not in _READER_CACHE:
        _READER_CACHE[key] = easyocr.Reader(languages)
    return _READER_CACHE[key]


def image_to_text(
    image_path: str,
    languages: Optional[List[str]] = None,
    reader: Any = None,
) -> str:
    """Extract text from an image file using EasyOCR.

    Raises FileNotFoundError if the image path does not exist, or RuntimeError
    if EasyOCR is not installed and no custom reader is injected.
    """
    path = Path(image_path)
    if not path.is_file():
        raise FileNotFoundError(f"Image file not found: {image_path}")

    if reader is None:
        if easyocr is None:
            raise RuntimeError(
                "EasyOCR is not installed. Install optional OCR dependencies "
                "(`pip install -e \".[ocr]\"`) or paste text directly."
            )
        reader = _get_reader(languages or ["en"])

    results = reader.readtext(str(path))
    extracted = " ".join(str(item[1]).strip() for item in results if len(item) >= 2 and str(item[1]).strip())
    return extracted.strip()


if __name__ == "__main__":
    img_path = input("Enter the path to the image: ").strip()
    try:
        print("Extracted Text:")
        print(image_to_text(img_path))
    except Exception as exc:
        print(f"Error: {exc}")
