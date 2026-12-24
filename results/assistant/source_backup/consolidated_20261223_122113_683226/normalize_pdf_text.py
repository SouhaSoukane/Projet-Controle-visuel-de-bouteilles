def normalize_pdf_text(text):

    text = unicodedata.normalize("NFC", text)

    text = text.replace("’", "'")

    text = text.replace("\u00a0", " ")

    text = re.sub(r"\s+", " ", text)

    return text.strip()
