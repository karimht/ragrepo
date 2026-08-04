# Contribuer

## Environnement de developpement

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Tests

```bash
pytest
```

Les tests marques `xfail` correspondent a des fonctionnalites non encore
implementees : ils servent de specification et doivent passer au vert au
fur et a mesure de l'implementation.

## Style

```bash
ruff check src/ scripts/ tests/
ruff format src/ scripts/ tests/
```

## Migrations SQL

Les fichiers de `sql/` sont joues dans l'ordre alphabetique au premier
demarrage du conteneur PostgreSQL uniquement. Pour rejouer le schema :

```bash
docker compose down -v && docker compose up -d
```

Toute nouvelle migration suit la numerotation : `004_*.sql`, etc.
