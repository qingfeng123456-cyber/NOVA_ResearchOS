from __future__ import annotations

from collections.abc import Iterable


def safe_divide(numerator: float, denominator: float) -> float:
    return numerator / denominator if denominator else 0.0


def precision_recall_f1(predicted: Iterable[str], expected: Iterable[str]) -> tuple[float, float, float]:
    predicted_set, expected_set = set(predicted), set(expected)
    true_positive = len(predicted_set & expected_set)
    precision = safe_divide(true_positive, len(predicted_set))
    recall = safe_divide(true_positive, len(expected_set))
    f1 = safe_divide(2 * precision * recall, precision + recall)
    return precision, recall, f1


def mean(values: Iterable[float]) -> float:
    items = list(values)
    return sum(items) / len(items) if items else 0.0

