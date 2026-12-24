from ragbench.chunk import HEADER_SIZE, SIZE, chunk_header, chunk_spans

LONG = "A paragraph about deployments.\n\n" * 200


def test_chunks_cover_the_text_without_gaps_or_oversized_pieces():
    for text in (LONG, "x" * (3 * SIZE)):
        spans = chunk_spans(text)
        assert spans[0][0] == 0 and spans[-1][1] == len(text)
        assert all(0 < end - start <= SIZE for start, end in spans)
        assert all(after[0] < before[1] for before, after in zip(spans, spans[1:]))


def test_header_names_the_document():
    assert chunk_header("google_drive", "Q3 plan", "Body") == "google drive: Q3 plan"

    thread = "\n\nMaya: retries are failing\nSam: on it"
    assert chunk_header("slack", "eng-ml", thread) == "Slack #eng-ml: Maya: retries are failing"
    typed_out = thread.replace("\n", "\\n")
    assert chunk_header("slack", "eng-ml", typed_out) == chunk_header("slack", "eng-ml", thread)
    assert chunk_header("slack", "1987654321", thread) == "Slack: Maya: retries are failing"

    link = "Sam: https://git.example/pr/7?tab=files (www.example.com/a) and s3://bucket/x please"
    assert chunk_header("slack", "docs", link) == "Slack #docs: Sam: () and please"

    assert len(chunk_header("slack", "eng-ml", "word " * 500)) <= HEADER_SIZE
