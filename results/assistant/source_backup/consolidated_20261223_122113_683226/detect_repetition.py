def detect_repetition(sentences):

    normalized_sentences = [
        remove_final_punctuation(sentence)
        for sentence in sentences
    ]

    return (
        len(normalized_sentences)
        != len(set(normalized_sentences))
    )
