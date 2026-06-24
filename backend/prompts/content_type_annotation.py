def get_annotation_prompt(chunks_text: str) -> tuple[str, str]:
    """Return (system_prompt, user_message) for content-type classification."""

    system_prompt = (
        "You are a content type classifier for educational materials. "
        "Given a list of text chunks from a technical book, classify each one.\n\n"
        "Classify each chunk into exactly one of these types:\n"
        "- concept: explains what something is, theory, definitions, \"why\" explanations\n"
        "- procedure: step-by-step instructions, commands, \"how to\" operations\n"
        "- example: code samples, demonstrations, worked examples\n"
        "- troubleshooting: error handling, common issues, debugging tips, \"if you encounter...\"\n"
        "- reference: links, citations, further reading, appendix references\n\n"
        "Respond with ONLY a JSON array of objects, each with \"chunk_id\" and \"content_type\" keys.\n"
        "Example output:\n"
        '[{"chunk_id": "chunk_001", "content_type": "concept"}, '
        '{"chunk_id": "chunk_002", "content_type": "procedure"}]'
    )

    user_message = (
        "Classify each of the following chunks:\n\n" + chunks_text
    )

    return system_prompt, user_message
