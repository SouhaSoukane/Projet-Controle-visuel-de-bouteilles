def normalize_quality_text(text):

    text = unicodedata.normalize("NFC", text)

    text = text.lower()

    text = text.replace("’", "'")

    text = re.sub(r"\s+", " ", text)

    return text.strip()
