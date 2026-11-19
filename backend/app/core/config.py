
import os


class Settings:
    APP_NAME = "Data Normalization Engine"
    APP_VERSION = "0.1.0"

    OLLAMA_BASE_URL = os.getenv(
        "OLLAMA_BASE_URL",
        "http://host.docker.internal:11434",
    ).rstrip("/")

    OLLAMA_MODEL = os.getenv(
        "OLLAMA_MODEL",
        "deepcoder:1.5b",
    )

    OLLAMA_NUM_CTX = int(os.getenv("OLLAMA_NUM_CTX", "8192"))
    OLLAMA_TEMPERATURE = float(
        os.getenv("OLLAMA_TEMPERATURE", "0.1")
    )
    OLLAMA_TOP_P = float(os.getenv("OLLAMA_TOP_P", "0.9"))
    OLLAMA_REPEAT_PENALTY = float(
        os.getenv("OLLAMA_REPEAT_PENALTY", "1.1")
    )

    MAX_UPLOAD_SIZE_MB = int(os.getenv("MAX_UPLOAD_SIZE_MB", "10"))

    MAX_CONTEXT_LENGTH = 2000
    REVIEW_THRESHOLD = 0.95


settings = Settings()
