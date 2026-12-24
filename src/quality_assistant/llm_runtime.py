"""Gestion du chargement local de Qwen sur CPU."""

import time
import shutil
import tempfile
import threading
import os

from pathlib import Path

from .config import (
    LLM_CONFIG,
    LLM_MODEL_PATH
)

_llm = None

_loading_time = None

_load_lock = threading.Lock()

_generation_lock = threading.Lock()


def is_llm_loaded():

    return _llm is not None


def get_llm_info():

    return {

        "modele": LLM_CONFIG["modele"],

        "quantification": LLM_CONFIG["quantification"],

        "charge": is_llm_loaded(),

        "fichier_disponible":
            LLM_MODEL_PATH.is_file(),

        "device": "cpu",

        "threads": LLM_CONFIG["n_threads"],

        "contexte": LLM_CONFIG["n_ctx"],

        "temps_chargement_s": _loading_time
    }


def prepare_local_model():

    if not LLM_MODEL_PATH.is_file():

        raise FileNotFoundError(
            f"Modèle Qwen introuvable : {LLM_MODEL_PATH}"
        )

    if LLM_MODEL_PATH.stat().st_size == 0:

        raise ValueError(
            "Le fichier du modèle est vide."
        )

    # Copie locale dans Colab

    if Path("/content").is_dir():

        local_dir = Path(
            "/content/llm_models"
        )

    else:

        local_dir = (
            Path(tempfile.gettempdir())
            / "genai_quality_lab"
            / "llm_models"
        )

    local_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    local_path = (
        local_dir / LLM_MODEL_PATH.name
    )

    if local_path.resolve() == LLM_MODEL_PATH.resolve():

        return local_path

    source_stat = LLM_MODEL_PATH.stat()

    copy_required = (

        not local_path.is_file()

        or local_path.stat().st_size
        != source_stat.st_size

        or local_path.stat().st_mtime_ns
        < source_stat.st_mtime_ns
    )

    if copy_required:

        temporary_path = local_path.with_suffix(
            ".gguf.part"
        )

        try:

            shutil.copy2(
                LLM_MODEL_PATH,
                temporary_path
            )

            if (
                temporary_path.stat().st_size
                != source_stat.st_size
            ):

                raise IOError(
                    "Copie incomplète du modèle."
                )

            os.replace(
                temporary_path,
                local_path
            )

        finally:

            temporary_path.unlink(
                missing_ok=True
            )

    return local_path


def get_llm():

    global _llm
    global _loading_time

    with _load_lock:

        if _llm is not None:

            return _llm

        try:

            from llama_cpp import Llama

        except (
            ImportError,
            OSError,
            RuntimeError
        ) as error:

            raise RuntimeError(
                "Impossible de charger llama-cpp-python. "
                "Vérifier son installation CPU."
            ) from error

        local_model = prepare_local_model()

        start = time.perf_counter()

        model = Llama(

            model_path=str(local_model),

            n_ctx=LLM_CONFIG["n_ctx"],

            n_batch=LLM_CONFIG["n_batch"],

            n_threads=LLM_CONFIG["n_threads"],

            n_threads_batch=LLM_CONFIG["n_threads"],

            n_gpu_layers=LLM_CONFIG["n_gpu_layers"],

            seed=LLM_CONFIG["seed"],

            chat_format=LLM_CONFIG["chat_format"],

            use_mmap=True,

            verbose=False
        )

        _loading_time = (
            time.perf_counter() - start
        )

        _llm = model

        return _llm


def create_chat_completion(**kwargs):

    with _generation_lock:

        model = get_llm()

        return model.create_chat_completion(
            **kwargs
        )


class LazyLanguageModel:

    """Accès au modèle uniquement lors d'une génération."""

    def create_chat_completion(self, **kwargs):

        return create_chat_completion(
            **kwargs
        )


llm = LazyLanguageModel()
