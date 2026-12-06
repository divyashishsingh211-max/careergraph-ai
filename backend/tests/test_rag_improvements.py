"""Phase E improvements: cached retrieval, new grounded guidance, link checks."""

import pytest

from app.data.career_knowledge import (
    find_document,
    get_knowledge_chunks,
    validate_knowledge_base,
)
from app.services.career_intelligence_service import (
    BM25Retriever,
    LLMValidationError,
    _retriever,
    validate_llm_answer,
)


def test_default_retriever_is_cached_between_requests():
    assert _retriever() is _retriever()


def test_retriever_still_accepts_an_injected_corpus():
    chunks = get_knowledge_chunks()
    retriever = _retriever(chunks)
    assert retriever is not _retriever()
    result = retriever.search("readiness", top_k=2)
    assert result.hits


def test_knowledge_base_includes_new_occupation_guidance():
    assert validate_knowledge_base() == []
    assert find_document("guidance:occupation-recommendations") is not None
    assert find_document("guidance:occupation-data-sources") is not None


def test_retrieval_finds_recommendation_methodology():
    retriever = BM25Retriever(get_knowledge_chunks())
    result = retriever.search(
        "How do occupation recommendations use TF-IDF similarity with O*NET data?",
        top_k=5,
    )
    titles = [hit.chunk.title for hit in result.hits]
    assert any("occupation recommendations" in title.lower() for title in titles)


def test_retrieval_finds_dataset_attribution_guidance():
    retriever = BM25Retriever(get_knowledge_chunks())
    result = retriever.search(
        "Which licences and versions apply to the ESCO and O*NET datasets?",
        top_k=5,
    )
    titles = [hit.chunk.title for hit in result.hits]
    assert any("data sources" in title.lower() for title in titles)


@pytest.mark.parametrize(
    "answer",
    [
        "Read this [S1]. mailto:someone@example.com",
        "Try this [S1]. javascript:alert(1)",
        "Download from ftp://example.invalid/file [S1].",
        "Open <a href='https://example.invalid'>this</a> [S1].",
        "Visit our site [S1]. www.example.invalid",
    ],
)
def test_answer_validation_rejects_more_link_schemes(answer):
    with pytest.raises(LLMValidationError):
        validate_llm_answer(answer, ["S1"])


def test_answer_validation_still_accepts_a_clean_cited_answer():
    answer = (
        "Use the deterministic roadmap order and confirm evidence before relying "
        "on a skill [S1]."
    )
    assert validate_llm_answer(answer, ["S1"]) == answer
