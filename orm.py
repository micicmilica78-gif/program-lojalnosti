"""Shared ORM operations. The domain and templates consume mutable dictionaries."""

from sqlalchemy import select


def attributes(model):
    return [getattr(model, col.key) for col in model.__mapper__.column_attrs]


def projection(model, *extra):
    """Select mapped attributes without collapsing duplicate rows from views."""
    return select(*attributes(model), *extra).select_from(model)


def rows(session, statement):
    return [dict(row) for row in session.execute(statement).mappings()]


def one(session, statement):
    row = session.execute(statement).mappings().first()
    return dict(row) if row is not None else None


def add(session, model, **values):
    """Flush now so generated keys and constraint failures reach the caller."""
    obj = model(**values)
    session.add(obj)
    session.flush()
    return obj
