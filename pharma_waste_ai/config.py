"""Application configuration for Pharma Waste AI."""

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
DATABASE_PATH = DATA_DIR / "pharma_waste_ai.db"


class Config:
    """Flask and application configuration."""

    SECRET_KEY = os.environ.get("PHARMA_AI_SECRET_KEY", "pharma-waste-ai-bca-major-project-dev-key")
    DATABASE = str(DATABASE_PATH)
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    JSON_SORT_KEYS = False
    APP_NAME = "PHARMA WASTE AI"
    APP_SUBTITLE = "AI in the Pharmaceutical Industry — BCA Major Project"
    DEMO_DISCLAIMER = (
        "Educational & Demonstration System Only: All datasets are 100% synthetic. "
        "Outputs are not clinically validated and do not constitute medical diagnosis, "
        "treatment advice, or regulatory safety determinations."
    )
