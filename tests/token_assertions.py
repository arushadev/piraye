def assert_token_tree(tokens, lower, upper):
    starts = [token.position[0] for token in tokens]
    assert starts == sorted(starts)
    for token in tokens:
        start, end = token.position
        assert lower <= start < end <= upper
        assert_token_tree(token.sub_tokens, start, end)
