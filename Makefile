.PHONY: help up down logs shell test lint ingest experiments clean

help:
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-14s\033[0m %s\n", $$1, $$2}'

up:  ## Demarrer la stack
	docker compose up -d

down:  ## Arreter la stack
	docker compose down

reset:  ## Arreter et supprimer les volumes (rejoue le schema SQL)
	docker compose down -v && docker compose up -d

logs:  ## Suivre les logs de l'API
	docker compose logs -f api

shell:  ## Ouvrir psql sur la base
	docker compose exec db psql -U rageval -d rageval

test:  ## Lancer les tests
	pytest -q

lint:  ## Verifier le style
	ruff check src/ scripts/ tests/

ingest:  ## Ingerer le corpus (strategie par defaut)
	python scripts/ingest.py --strategy recursive

experiments:  ## Lancer la campagne complete
	python scripts/run_experiments.py --config configs/experiments.yaml

clean:  ## Supprimer les caches
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	rm -rf .pytest_cache .ruff_cache
