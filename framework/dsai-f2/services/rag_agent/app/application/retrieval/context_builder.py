def build_context(results: list) -> str:
    context_parts = []

    for r in results:
        text = r.payload.get("text")

        if not text:
            continue  # skip garbage

        context_parts.append(text.strip())

    return "\n\n---\n\n".join(context_parts)