from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import dataclass

from nova.schemas import PaperCard


TOKEN_RE = re.compile(r"[A-Za-z0-9_]+|[\u4e00-\u9fff]")
EXPANSIONS = {
    "conflict": ("contradict", "disagree", "冲突", "反对"),
    "evidence": ("result", "finding", "证据", "结果"),
    "leakage": ("test", "hyperparameter", "泄漏", "调参"),
}


def tokenize(text: str) -> list[str]:
    return [token.lower() for token in TOKEN_RE.findall(text)]


def expand_query(query: str) -> str:
    lowered = query.lower()
    extras: list[str] = []
    for key, values in EXPANSIONS.items():
        if key in lowered or any(value in query for value in values):
            extras.extend(values)
    return " ".join([query, *extras])


@dataclass(frozen=True, slots=True)
class SearchHit:
    paper_id: str
    passage_id: str
    score: float
    text: str
    locator: str


class LocalCorpusProvider:
    def search(
        self,
        query: str,
        papers: list[PaperCard],
        top_k: int = 5,
        query_expansion: bool = True,
    ) -> list[SearchHit]:
        if top_k < 1:
            raise ValueError("top_k must be positive")
        tokens = tokenize(expand_query(query) if query_expansion else query)
        documents: list[tuple[PaperCard, object, list[str]]] = []
        for paper in papers:
            for passage in paper.passages:
                documents.append((paper, passage, tokenize(f"{paper.title} {passage.text}")))
        if not documents:
            return []
        document_frequency = Counter(
            token for token in set(tokens) for _, _, doc_tokens in documents if token in set(doc_tokens)
        )
        hits: list[SearchHit] = []
        for paper, passage, doc_tokens in documents:
            frequencies = Counter(doc_tokens)
            score = 0.0
            for token in tokens:
                df = document_frequency[token]
                if not df:
                    continue
                idf = math.log((len(documents) + 1) / (df + 0.5)) + 1
                score += frequencies[token] * idf / (frequencies[token] + 1.2)
            if score > 0:
                hits.append(
                    SearchHit(
                        paper_id=paper.paper_id,
                        passage_id=passage.passage_id,
                        score=round(score, 6),
                        text=passage.text,
                        locator=passage.locator,
                    )
                )
        return sorted(hits, key=lambda hit: (-hit.score, hit.paper_id, hit.passage_id))[:top_k]


def search_corpus(query: str, papers: list[dict], top_k: int = 5, query_expansion: bool = True) -> list[dict]:
    parsed = [PaperCard.model_validate(paper) for paper in papers]
    return [
        {
            "paper_id": hit.paper_id,
            "passage_id": hit.passage_id,
            "score": hit.score,
            "text": hit.text,
            "locator": hit.locator,
        }
        for hit in LocalCorpusProvider().search(query, parsed, top_k, query_expansion)
    ]

