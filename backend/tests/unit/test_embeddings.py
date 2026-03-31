import pytest

from codex.core.embeddings import embed_query, embed_texts, init_embedding_model


@pytest.fixture(scope="module", autouse=True)
def _load_model() -> None:
    init_embedding_model()


def test_embed_single_text() -> None:
    vectors = embed_texts(["Hello world"])
    assert len(vectors) == 1
    assert len(vectors[0]) == 384  # all-MiniLM-L6-v2 produces 384-dim


def test_embed_batch() -> None:
    texts = ["First document", "Second document", "Third document"]
    vectors = embed_texts(texts)
    assert len(vectors) == 3
    for v in vectors:
        assert len(v) == 384


def test_embed_query_returns_vector() -> None:
    vector = embed_query("What is the meaning of life?")
    assert len(vector) == 384


def test_similar_texts_closer_than_dissimilar() -> None:
    import numpy as np

    vecs = embed_texts([
        "The cat sat on the mat",
        "A kitten was sitting on a rug",
        "Quantum physics explains particle behavior",
    ])

    def cosine_sim(a: list[float], b: list[float]) -> float:
        a_np, b_np = np.array(a), np.array(b)
        return float(np.dot(a_np, b_np) / (np.linalg.norm(a_np) * np.linalg.norm(b_np)))

    sim_related = cosine_sim(vecs[0], vecs[1])
    sim_unrelated = cosine_sim(vecs[0], vecs[2])
    assert sim_related > sim_unrelated
