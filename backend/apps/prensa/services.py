"""Business services for the media directory (feature 04).

The archive/delete guard against open payment obligations lives behind a stable
interface so feature 05 (payments) can implement it without touching the API.
In feature 04 no obligations exist yet, so the service reports none.
"""


def tiene_obligaciones_abiertas(medio) -> bool:
    """Return whether ``medio`` has pending or overdue payment obligations.

    Stable interface: feature 05 replaces this body. Archive and definitive
    deletion already call it, wiring the annex rule from the start.
    """
    return False
