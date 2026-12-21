from ragbench.chunk import SIZE, chunk_spans

LONG = "A paragraph about deployments.\n\n" * 200


def test_chunks_cover_the_text_without_gaps_or_oversized_pieces():
    for text in (LONG, "x" * (3 * SIZE)):
        spans = chunk_spans(text)
        assert spans[0][0] == 0 and spans[-1][1] == len(text)
        assert all(0 < end - start <= SIZE for start, end in spans)
        assert all(after[0] < before[1] for before, after in zip(spans, spans[1:]))
