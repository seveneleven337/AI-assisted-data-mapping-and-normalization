
.PHONY: build test up down logs config

COMPOSE = docker compose --env-file .env.dev

build:
	$(COMPOSE) build

test:
	$(COMPOSE) run --rm backend python -m pytest

up:
	$(COMPOSE) up --build -d

down:
	$(COMPOSE) down

logs:
	$(COMPOSE) logs -f

config:
	$(COMPOSE) config