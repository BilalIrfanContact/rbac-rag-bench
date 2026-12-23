from ragbench.rewrite import parse_queries


def test_each_kind_of_query_is_read_and_a_missing_one_is_left_out():
    reply = "KEYWORDS: a: b  \nTITLE: “EXP-002” costs\nPASSAGE: It is $2."
    assert parse_queries(reply) == {
        "KEYWORDS": "a: b",
        "TITLE": "“EXP-002” costs",
        "PASSAGE": "It is $2.",
    }
    assert parse_queries("**TITLE:** x\nPASSAGE:\n") == {"TITLE": "x"}
