.PHONY: build test up down

build:
	docker compose build

test:
	docker compose run --rm backend python -m pytest

up:
	docker compose up

down:
	docker compose down