def compute_file_sha256(file_path):

    digest = hashlib.sha256()

    with open(file_path, "rb") as file:

        for block in iter(
            lambda: file.read(65536),
            b""
        ):

            digest.update(block)

    return digest.hexdigest()
