"""Tests des strategies de decoupage.

Ces tests echouent tant que les strategies ne sont pas implementees :
c'est voulu, ils servent de specification.
"""

import pytest

from rag_eval.ingestion.chunking import get_strategy


def test_unknown_strategy_is_rejected():
    with pytest.raises(ValueError, match="Strategie inconnue|Stratégie inconnue"):
        get_strategy("inexistante")


def test_fixed_rejects_overlap_greater_than_size():
    with pytest.raises(ValueError):
        get_strategy("fixed", chunk_size=100, overlap=100)


@pytest.mark.xfail(reason="Strategie non encore implementee", raises=NotImplementedError)
def test_fixed_respects_chunk_size():
    strategy = get_strategy("fixed", chunk_size=100, overlap=20)
    chunks = strategy.split("mot " * 200)
    assert all(len(c.content) <= 100 for c in chunks)


@pytest.mark.xfail(reason="Strategie non encore implementee", raises=NotImplementedError)
def test_recursive_preserves_section_path():
    strategy = get_strategy("recursive", chunk_size=200)
    chunks = strategy.split("## Introduction\n\nContenu de la section.\n")
    assert any(c.section_path for c in chunks)
