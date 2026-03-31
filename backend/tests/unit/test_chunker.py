from codex.core.chunker import Chunk, chunk_pages


def test_single_page_single_chunk() -> None:
    pages = [("This is a simple sentence.", 1)]
    chunks = chunk_pages(pages, target_tokens=500)
    assert len(chunks) == 1
    assert chunks[0].page_numbers == [1]
    assert chunks[0].chunk_index == 0


def test_multiple_pages_merged() -> None:
    pages = [
        ("First page content.", 1),
        ("Second page content.", 2),
    ]
    chunks = chunk_pages(pages, target_tokens=500)
    assert len(chunks) == 1
    assert chunks[0].page_numbers == [1, 2]


def test_large_text_splits_into_multiple_chunks() -> None:
    long_text = ". ".join(f"Sentence number {i} with some padding text" for i in range(50))
    pages = [(long_text, 1)]
    chunks = chunk_pages(pages, target_tokens=100, overlap_sentences=2)
    assert len(chunks) > 1
    # Verify chunk indices are sequential
    for i, chunk in enumerate(chunks):
        assert chunk.chunk_index == i


def test_overlap_sentences() -> None:
    # Use proper sentence endings so the splitter can detect boundaries
    sentences = " ".join(f"Sentence number {i} ends here." for i in range(30))
    pages = [(sentences, 1)]
    chunks = chunk_pages(pages, target_tokens=50, overlap_sentences=2)
    assert len(chunks) > 1
    # Verify chunk indices are sequential
    for i, chunk in enumerate(chunks):
        assert chunk.chunk_index == i


def test_empty_input() -> None:
    chunks = chunk_pages([])
    assert chunks == []


def test_whitespace_only_pages() -> None:
    pages = [("   \n\n  ", 1)]
    chunks = chunk_pages(pages)
    assert chunks == []


def test_paragraph_boundary_splitting() -> None:
    text = "First paragraph here.\n\nSecond paragraph here."
    pages = [(text, 1)]
    chunks = chunk_pages(pages, target_tokens=500)
    assert len(chunks) == 1
    assert "First paragraph" in chunks[0].text
    assert "Second paragraph" in chunks[0].text
