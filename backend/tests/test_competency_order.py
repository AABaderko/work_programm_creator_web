"""Тесты естественного порядка индексов компетенций."""

from __future__ import annotations

from app.core.competency_order import competency_index_key


def test_indexes_are_sorted_naturally() -> None:
    values = ["ОК 10", "ПК 1.10", "ОК 2", "ПК 1.2", "ОК 1", "ПК 1.5*"]

    assert sorted(values, key=competency_index_key) == [
        "ОК 1",
        "ОК 2",
        "ОК 10",
        "ПК 1.2",
        "ПК 1.5*",
        "ПК 1.10",
    ]


def test_leading_zeros_and_trailing_dot() -> None:
    assert competency_index_key("ОК 01") == competency_index_key("ОК 1")
    assert competency_index_key("ОК 1.") > competency_index_key("ОК 1")
