def generate_quality_interpretation_v3(
    report_data,
    max_tokens=80
):

    messages = build_quality_prompt_v3(report_data)

    ram_before = (
        process.memory_info().rss / 1024**3
    )

    start_time = time.perf_counter()

    response = llm.create_chat_completion(

        messages=messages,

        max_tokens=max_tokens,

        temperature=0.0,

        repeat_penalty=1.1,

        seed=42
    )

    duration = time.perf_counter() - start_time

    ram_after = (
        process.memory_info().rss / 1024**3
    )

    choice = response["choices"][0]

    generated_text = (
        choice["message"]["content"] or ""
    ).strip()

    usage = response["usage"]

    generated_tokens = usage["completion_tokens"]

    return {

        "modele": "Qwen2.5-1.5B-Instruct",

        "quantification": "Q4_K_M",

        "device": "CPU",

        "version_prompt": "V3",

        "strategie": "Few-shot prompting",

        "nombre_exemples": 2,

        "texte_genere": generated_text,

        "tokens_entree": usage["prompt_tokens"],

        "tokens_generes": generated_tokens,

        "tokens_totaux": usage["total_tokens"],

        "temps_generation_s": duration,

        "tokens_par_seconde": (
            generated_tokens / duration
            if duration > 0 else 0
        ),

        "fin_generation": choice["finish_reason"],

        "ram_avant_gio": ram_before,

        "ram_processus_gio": ram_after,

        "statut_verification": "En attente"
    }