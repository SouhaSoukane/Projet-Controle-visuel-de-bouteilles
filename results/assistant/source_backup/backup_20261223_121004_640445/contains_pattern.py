def contains_pattern(text, patterns):

    return any(
        re.search(pattern, text, flags=re.IGNORECASE)
        is not None
        for pattern in patterns
    )
