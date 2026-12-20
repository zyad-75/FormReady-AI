from io import BytesIO
from pathlib import Path

import pytesseract
import pypdfium2 as pdfium

from PIL import Image, ImageOps


# Project paths
BASE_DIR = Path(__file__).resolve().parents[2]

TESSDATA_DIR = BASE_DIR / "data" / "tessdata"

TESSERACT_PATH = Path(
    r"C:\Program Files\Tesseract-OCR\tesseract.exe"
)


# Configure Tesseract executable
pytesseract.pytesseract.tesseract_cmd = str(
    TESSERACT_PATH
)


class OCRReader:

    def read_image(self, image):

        # Validate image size
        if image.width * image.height > 16_000_000:

            raise ValueError("Image is too large")

        # Validate language files
        for language in ["eng", "ara"]:

            language_file = (
                TESSDATA_DIR / f"{language}.traineddata"
            )

            if not language_file.is_file():

                raise ValueError(
                    f"Missing language file: {language}"
                )

        # Preprocess image
        image = ImageOps.exif_transpose(image)

        image = image.convert("L")

        image = ImageOps.autocontrast(image)

        # Tesseract configuration
        config = (
            "--oem 1 --psm 6 "
            f"--tessdata-dir {TESSDATA_DIR.as_posix()}"
        )

        try:

            text = pytesseract.image_to_string(
                image,
                lang="eng+ara",
                config=config,
                timeout=30
            )

            return text.strip()

        except (
            pytesseract.TesseractError,
            pytesseract.TesseractNotFoundError,
            RuntimeError
        ) as error:

            print("OCR ERROR:", repr(error))

            raise ValueError(
                "OCR processing failed"
            ) from error

    def extract_from_image(self, content):

        with Image.open(
            BytesIO(content),
            formats=["PNG", "JPEG"]
        ) as image:

            return self.read_image(image)

    def extract_pdf_page(self, content, page_index):

        pdf = pdfium.PdfDocument(content)

        try:

            page = pdf[page_index]

            try:

                width, height = page.get_size()

                scale = min(
                    2.5,
                    3000 / max(width, height)
                )

                bitmap = page.render(scale=scale)

                try:

                    image = bitmap.to_pil().copy()

                finally:

                    bitmap.close()

                return self.read_image(image)

            finally:

                page.close()

        finally:

            pdf.close()