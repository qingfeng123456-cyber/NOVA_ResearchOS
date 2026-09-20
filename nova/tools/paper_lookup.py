from __future__ import annotations

from nova.schemas import PaperCard


def lookup_paper(paper_id: str, papers: list[dict]) -> dict:
    for raw in papers:
        paper = PaperCard.model_validate(raw)
        if paper.paper_id == paper_id:
            return paper.model_dump(mode="json")
    raise KeyError(paper_id)

