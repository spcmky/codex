from codex.core.citations import extract_citations, validate_citations


def test_extract_single_citation() -> None:
    text = "According to [Source 1], the results show improvement."
    assert extract_citations(text) == [1]


def test_extract_multiple_citations() -> None:
    text = "As shown in [Source 1] and [Source 3], with [Source 2] supporting."
    assert extract_citations(text) == [1, 2, 3]


def test_extract_duplicate_citations() -> None:
    text = "[Source 1] states this. [Source 1] also states that."
    assert extract_citations(text) == [1]


def test_extract_no_citations() -> None:
    text = "This answer has no citations at all."
    assert extract_citations(text) == []


def test_validate_all_valid() -> None:
    text = "[Source 1] and [Source 2] are referenced."
    assert validate_citations(text, max_source=3) == []


def test_validate_out_of_range() -> None:
    text = "[Source 1] and [Source 5] are referenced."
    invalid = validate_citations(text, max_source=3)
    assert invalid == [5]


def test_validate_zero_is_invalid() -> None:
    text = "[Source 0] should not exist."
    invalid = validate_citations(text, max_source=3)
    assert invalid == [0]
