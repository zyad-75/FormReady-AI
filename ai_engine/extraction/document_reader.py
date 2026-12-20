from io import BytesIO
from pathlib import Path

from pypdf import PdfReader
from PIL import UnidentifiedImageError

from ai_engine.extraction.ocr_reader import OCRReader


class DocumentReader:

    MAX_TEXT_LENGTH = 1500

    def __init__(self):

        self.ocr = OCRReader()

    def extract(self, filename, content):

        extension = Path(filename).suffix.lower()

        ocr_used = False

        pages_without_text = []

        if extension == ".pdf":

            reader = PdfReader(BytesIO(content))

            if reader.is_encrypted:
                raise ValueError("Encrypted PDF is not supported")

            if len(reader.pages) > 10:
                raise ValueError("Maximum 10 pages allowed")

            pages = []

            for index, page in enumerate(reader.pages):

                page_text = page.extract_text() or ""

                if not page_text.strip():

                    page_text = self.ocr.extract_pdf_page(
                        content,
                        index
                    )

                    ocr_used = True

                if not page_text.strip():

                    pages_without_text.append(index + 1)

                pages.append(page_text)

            text = "\n".join(pages)

        elif extension == ".txt":

            text = content.decode("utf-8-sig")

        elif extension in [".png", ".jpg", ".jpeg"]:

            try:

                text = self.ocr.extract_from_image(content)

            except UnidentifiedImageError as error:

                raise ValueError("Invalid image") from error

            ocr_used = True

        else:

            raise ValueError(
                "Supported formats: PDF, TXT, PNG, JPG"
            )

        text = text.strip()

        if not text:

            raise ValueError("No readable text found")

        return {
            "filename": Path(filename).name,
            "text": text[:self.MAX_TEXT_LENGTH],
            "original_characters": len(text),
            "truncated": len(text) > self.MAX_TEXT_LENGTH,
            "pages_without_text": pages_without_text,
            "ocr_used": ocr_used
        }