"""Tests des metriques de recuperation."""

import math

from rag_eval.evaluation.retrieval_metrics import (
    ndcg_at_k,
    precision_at_k,
    recall_at_k,
    reciprocal_rank,
)

DOC_A = (1, 1)
DOC_B = (1, 2)
DOC_C = (2, 1)


def test_recall_perfect():
    assert recall_at_k([DOC_A, DOC_B], {DOC_A, DOC_B}, k=2) == 1.0


def test_recall_partial():
    assert recall_at_k([DOC_A, DOC_C], {DOC_A, DOC_B}, k=2) == 0.5


def test_recall_respects_k():
    # DOC_B est present mais hors du top-1
    assert recall_at_k([DOC_C, DOC_B], {DOC_B}, k=1) == 0.0


def test_recall_undefined_without_ground_truth():
    # Question sans reponse attendue : le rappel n'a pas de sens
    assert math.isnan(recall_at_k([DOC_A], set(), k=1))


def test_precision():
    assert precision_at_k([DOC_A, DOC_C], {DOC_A}, k=2) == 0.5


def test_reciprocal_rank_second_position():
    assert reciprocal_rank([DOC_C, DOC_A], {DOC_A}) == 0.5


def test_reciprocal_rank_no_hit():
    assert reciprocal_rank([DOC_C], {DOC_A}) == 0.0


def test_ndcg_rewards_correct_order():
    relevance = {DOC_A: 3, DOC_B: 1}
    good = ndcg_at_k([DOC_A, DOC_B], relevance, k=2)
    bad = ndcg_at_k([DOC_B, DOC_A], relevance, k=2)
    assert good == 1.0
    assert bad < good
