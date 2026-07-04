"""Documento Beanie `events` — ver DATABASE.md sección 4.

`ubicacion_geo` NO está en database.md: es un campo derivado agregado acá
porque el índice `2dsphere` que pide database.md requiere GeoJSON válido
(`{"type": "Point", "coordinates": [lng, lat]}`), y el campo documentado
`ubicacion.coordenadas` es un objeto simple `{lat, lng}` — un `2dsphere` no
se puede construir sobre esa forma. `event_service` mantiene `ubicacion_geo`
sincronizado automáticamente a partir de `ubicacion.coordenadas` en cada
create/update; el resto del código (y la API pública) solo conoce
`ubicacion.coordenadas` tal como lo documenta database.md.
"""

from datetime import datetime

from beanie import Document, PydanticObjectId
from pydantic import BaseModel, Field
from pymongo import IndexModel

from app.core.time import utcnow
from app.models.enums import (
    CategoriaEvento,
    EstadoEvento,
    Modalidad,
    TipoCampoFormulario,
    Visibilidad,
)


class Coordenadas(BaseModel):
    lat: float
    lng: float


class Ubicacion(BaseModel):
    direccion: str | None = None
    ciudad: str | None = None
    coordenadas: Coordenadas | None = None
    campus_o_referencia: str | None = None


class CampoFormulario(BaseModel):
    campo: str
    tipo: TipoCampoFormulario
    opciones: list[str] = Field(default_factory=list)
    obligatorio: bool = False


class Event(Document):
    institucion_id: PydanticObjectId
    creado_por: PydanticObjectId
    titulo: str
    descripcion: str
    categoria: CategoriaEvento
    tags: list[str] = Field(default_factory=list)
    modalidad: Modalidad
    ubicacion: Ubicacion = Field(default_factory=Ubicacion)
    link_virtual: str | None = None
    fecha_hora_inicio: datetime
    fecha_hora_fin: datetime
    cupo_maximo: int | None = None
    inscritos_actuales: int = 0
    en_espera_actual: int = 0
    visibilidad: Visibilidad = Visibilidad.PRIVADO
    requiere_verificacion_documento: bool = False
    es_pagado: bool = False
    precio_simulado: float | None = None
    moneda: str | None = None
    imagen_banner_url: str | None = None
    formulario_asistencia_campos: list[CampoFormulario] = Field(default_factory=list)
    estado: EstadoEvento = EstadoEvento.BORRADOR
    motivo_cancelacion: str | None = None
    calificacion_promedio: float = 0.0
    total_resenas: int = 0
    # Derivado — ver docstring del módulo. No editar directamente, lo mantiene
    # `event_service._sync_ubicacion_geo`.
    ubicacion_geo: dict | None = None
    created_at: datetime = Field(default_factory=utcnow)
    updated_at: datetime = Field(default_factory=utcnow)

    class Settings:
        name = "events"
        indexes = [
            "institucion_id",
            "visibilidad",
            "estado",
            "categoria",
            "fecha_hora_inicio",
            IndexModel([("ubicacion_geo", "2dsphere")]),
        ]
