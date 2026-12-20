import os
import requests

from pathlib import Path
from dotenv import load_dotenv


BASE_DIR = Path(__file__).resolve().parents[1]


load_dotenv(BASE_DIR / ".env", override=True)

class ModelClient:

    def __init__(self):

        self.base_url = os.getenv(
            "MODEL_API_URL", ""
        ).rstrip("/")

        self.api_key = os.getenv(
            "FORMREADY_API_KEY", "349d79112f78"
        )

        if not self.base_url.startswith("https://"):
            raise ValueError("Valid HTTPS API URL is required")

        if not self.api_key:
            raise ValueError("API Key is missing")

        self.headers = {
            "X-API-Key": self.api_key,
            "ngrok-skip-browser-warning": "true"
        }

    def health_check(self):

        response = requests.get(
            f"{self.base_url}/health",
            headers=self.headers,
            timeout=15
        )

        response.raise_for_status()

        return response.json()

    def predict(self, instruction, input_data):

        payload = {
            "instruction": instruction,
            "input": input_data
        }

        response = requests.post(
            f"{self.base_url}/predict",
            json=payload,
            headers=self.headers,
            timeout=120
        )

        response.raise_for_status()

        result = response.json()

        return result["response"]