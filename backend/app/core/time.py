"""Utilidades de fecha/hora — todo en UTC (ver CLAUDE.md sección 3)."""

from datetime import UTC, datetime


def utcnow() -> datetime:
    return datetime.now(UTC)


def ensure_aware(value: datetime) -> datetime:
    """Adjunta `tzinfo=UTC` si `value` es naive.

    Motor/BSON no guarda tzinfo: cualquier datetime leído de Mongo vuelve
    naive aunque se haya guardado en UTC, lo que rompe comparaciones directas
    contra `utcnow()` (`TypeError: can't compare offset-naive and
    offset-aware datetimes`). Todo lo que se guarda en este proyecto ya es
    UTC (regla de CLAUDE.md), así que adjuntar UTC acá es seguro.
    """
    return value if value.tzinfo is not None else value.replace(tzinfo=UTC)
