def matches_allowed_pattern(text, patterns):

    return any(
        re.fullmatch(pattern, text) is not None
        for pattern in patterns
    )
