def normalize_tags(tags: str | None):
    if not tags:
        return None
    return ",".join(t.strip().lower() for t in tags.split(","))
