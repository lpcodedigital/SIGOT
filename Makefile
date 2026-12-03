SHELL := /bin/bash

COMPOSE := docker compose -f infra/docker-compose.yml -f infra/docker-compose.dev.yml

.PHONY: help dev down init-db verify test lint migrate shell logs seed clean

help:
	@echo "SIGOT — atajos de desarrollo (la puerta de calidad es scripts/verify.sh)"
	@echo "  make dev       # init-db + docker compose up (db, backend, frontend)"
	@echo "  make down      # detener y eliminar contenedores"
	@echo "  make init-db   # aprovisionar roles y PostGIS (idempotente)"
	@echo "  make verify    # ejecutar scripts/verify.sh"
	@echo "  make test      # pytest del backend"
	@echo "  make lint      # ruff + eslint"
	@echo "  make migrate   # migraciones como rol sigot_migrate"
	@echo "  make shell     # shell de Django"
	@echo "  make logs      # seguir logs de los servicios"
	@echo "  make seed      # semillas (no definidas todavía)"
	@echo "  make clean     # down + borrar volúmenes"

dev: init-db
	$(COMPOSE) up

down:
	$(COMPOSE) down

init-db:
	$(COMPOSE) up -d --wait db
	@attempt=1; \
	until $(COMPOSE) exec -T db psql -U sigot_admin -d sigot -v ON_ERROR_STOP=1 -f /opt/sigot/init/010-roles.sql; do \
		if [ $$attempt -ge 15 ]; then echo "init-db: no se pudo inicializar la BD"; exit 1; fi; \
		attempt=$$((attempt + 1)); echo "init-db: la BD aún arranca, reintento $$attempt..."; sleep 2; \
	done

verify:
	bash scripts/verify.sh

test:
	$(COMPOSE) run --rm backend sh -c 'DATABASE_URL="$$DATABASE_URL_MIGRATE" python -m pytest'

lint:
	$(COMPOSE) run --rm --no-deps backend ruff check backend/
	$(COMPOSE) run --rm --no-deps backend ruff format --check backend/
	$(COMPOSE) run --rm --no-deps frontend npm run lint

migrate:
	$(COMPOSE) exec -T backend sh -c 'DATABASE_URL="$$DATABASE_URL_MIGRATE" python backend/manage.py migrate'

shell:
	$(COMPOSE) exec backend python backend/manage.py shell

logs:
	$(COMPOSE) logs -f

seed:
	$(COMPOSE) exec -T backend python backend/manage.py shell -c "print('seed: no hay semillas definidas todavía')"

clean:
	$(COMPOSE) down -v --remove-orphans
