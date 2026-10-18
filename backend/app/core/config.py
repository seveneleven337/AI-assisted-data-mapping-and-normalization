import os


class Settings:
    APP_NAME = "Data Normalization Engine"
    APP_VERSION = "0.1.0"

    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
    GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")

    MAX_UPLOAD_SIZE_MB = int(os.getenv("MAX_UPLOAD_SIZE_MB", "10"))

    # Longest free-text context a user can add about the fields.
    MAX_CONTEXT_LENGTH = 2000

    # Demonstration threshold from the design document. Mappings below it
    # should be reviewed by a person. It is a system policy and can change.
    REVIEW_THRESHOLD = 0.95


settings = Settings()
