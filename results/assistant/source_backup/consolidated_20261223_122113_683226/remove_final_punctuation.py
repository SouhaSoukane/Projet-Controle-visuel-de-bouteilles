def remove_final_punctuation(sentence):

    return re.sub(
        r"[.!?]+$",
        "",
        sentence
    ).strip()
