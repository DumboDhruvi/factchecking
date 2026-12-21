"""Interactive CLI input helper for text or image claims."""

from __future__ import annotations

from image_to_text import image_to_text


def input_func() -> str:
    """Prompt the user to choose image OCR (1) or direct text input (2)."""
    while True:
        print("Hello User! Enter 1 for image, 2 for text")
        choice = input("Enter: ").strip()
        if choice == "1":
            path = input("Enter the path to the image: ").strip()
            return image_to_text(path)
        if choice == "2":
            return input("Enter the text: ").strip()
        print("Invalid input — please enter 1 for image or 2 for text.")
