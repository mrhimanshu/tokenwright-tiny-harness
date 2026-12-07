def total_pages(n_items: int, per_page: int) -> int:
    if n_items <= 0:
        return 0
    return (n_items + per_page - 1) // per_page


def paginate(items, page: int, per_page: int = 10):
    """Return the items on a 1-based page number."""
    start = (page - 1) * per_page
    return items[start:start + per_page]
