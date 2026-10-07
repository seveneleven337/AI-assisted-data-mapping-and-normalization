from app.core.config import settings


def main() -> None:
    print(f"{settings.APP_NAME} v{settings.APP_VERSION}")


if __name__ == "__main__":
    main()