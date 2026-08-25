"""Session backed wishlist so guests can save dresses without an account."""

from django.conf import settings

WISHLIST_SESSION_ID = getattr(settings, 'WISHLIST_SESSION_ID', 'wishlist')


def get_wishlist(session):
    """Return the list of dress ids saved in this session."""
    return session.get(WISHLIST_SESSION_ID, [])


def toggle(session, dress_id):
    """Add or remove a dress id. Returns ``True`` when it ends up saved."""
    dress_id = int(dress_id)
    items = list(get_wishlist(session))
    if dress_id in items:
        items.remove(dress_id)
        saved = False
    else:
        items.append(dress_id)
        saved = True
    session[WISHLIST_SESSION_ID] = items
    session.modified = True
    return saved


def remove(session, dress_id):
    dress_id = int(dress_id)
    items = list(get_wishlist(session))
    if dress_id in items:
        items.remove(dress_id)
        session[WISHLIST_SESSION_ID] = items
        session.modified = True


def clear(session):
    session[WISHLIST_SESSION_ID] = []
    session.modified = True


def count(session):
    return len(get_wishlist(session))
