from app.generation import NO_ANSWER, build_prompt, check_citations, generate_answer

CHUNKS = [
    {"document": "refunds.md", "text": "Refunds take five days."},
    {"document": "shipping.md", "text": "Shipping is free."},
]


def test_prompt_numbers_the_sources():
    prompt = build_prompt("How long?", CHUNKS)
    assert "[1] (from refunds.md)" in prompt
    assert "[2] (from shipping.md)" in prompt


def test_only_cited_sources_are_returned():
    _, sources = check_citations("It is free [2].", CHUNKS)
    assert [source["document"] for source in sources] == ["shipping.md"]


def test_invented_citations_are_removed():
    answer, sources = check_citations("Five days [1][9].", CHUNKS)
    assert answer == "Five days [1]."
    assert len(sources) == 1


def test_no_chunks_means_no_model_call():
    assert generate_answer("anything", []) == (NO_ANSWER, [])
