import os
from pathlib import Path

import requests
from dotenv import dotenv_values


ROOT_DIR = Path(__file__).resolve().parents[1]

config = dotenv_values(ROOT_DIR / ".env")


class ModelClient:

    def __init__(self):
        self.base_url = "http://127.0.0.1:8001"

        self.api_key = (
            config.get("FORMREADY_API_KEY")
            or os.getenv("FORMREADY_API_KEY", "")
        )

    def health_check(self):

        with requests.Session() as session:

            session.trust_env = False

            response = session.get(
                f"{self.base_url}/health",
                timeout=10
            )

            response.raise_for_status()

            return response.json()

    def predict(self, instruction, input_data):

        payload = {
            "instruction": instruction,
            "input": input_data
        }

        headers = {
            "X-API-Key": self.api_key,
            "Content-Type": "application/json"
        }

        with requests.Session() as session:

            session.trust_env = False

            response = session.post(
                f"{self.base_url}/predict",
                json=payload,
                headers=headers,
                timeout=240
            )

            response.raise_for_status()

            return response.json()["response"]