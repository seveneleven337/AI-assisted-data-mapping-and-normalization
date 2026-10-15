import os


class Settings:
    APP_NAME = "Data Normalization Engine"
    APP_VERSION = "0.1.0"

    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
    GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")


settings = Settings()