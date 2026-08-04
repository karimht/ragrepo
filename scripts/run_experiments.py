#!/usr/bin/env python3
"""Execution d'une campagne d'experimentations.

Usage :
    python scripts/run_experiments.py --config configs/experiments.yaml
    python scripts/run_experiments.py --only E3

Chaque configuration est jouee sur l'integralite du jeu de test, et les
resultats bruts sont conserves dans `query_results` — ce qui permet de
recalculer les metriques sans relancer les appels au LLM.
"""

from __future__ import annotations

import argparse
from pathlib import Path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=Path("configs/experiments.yaml"))
    parser.add_argument("--only", help="Ne jouer qu'une experience (E1..E6)")
    parser.add_argument("--output", type=Path, default=Path("results"))
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Afficher les configurations sans les executer.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    # TODO: implementer
    #
    #   1. Charger le fichier de configuration.
    #   2. Pour chaque configuration : creer un experiment_run.
    #   3. Pour chaque question du jeu de test : recuperer, generer,
    #      mesurer latence et tokens, stocker dans query_results.
    #   4. Calculer les metriques de recuperation et de generation.
    #   5. Exporter en CSV et JSON dans --output.
    #
    # Prevoir la reprise sur erreur : une campagne complete represente
    # plusieurs milliers d'appels au LLM, et perdre l'ensemble sur un
    # timeout reseau serait couteux.
    raise NotImplementedError


if __name__ == "__main__":
    main()
