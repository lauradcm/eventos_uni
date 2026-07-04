"""DTOs de request/response para `/events/*` — ver api.md sección 4."""

from datetime import datetime

from pydantic import BaseModel, Field

from app.models.enums import (
    CategoriaEvento,
    EstadoEvento,
    Modalidad,
    TipoCampoFormulario,
    Visibilidad,
)


class CoordenadasSchema(BaseModel):
    lat: float
    lng: float


class UbicacionSchema(BaseModel):
    direccion: str | None = None
    ciudad: str | None = None
    coordenadas: CoordenadasSchema | None = None
    campus_o_referencia: str | None = None


class CampoFormularioSchema(BaseModel):
    campo: str
    tipo: TipoCampoFormulario
    opciones: list[str] = Field(default_factory=list)
    obligatorio: bool = False


class CreateEventRequest(BaseModel):
    titulo: str = Field(min_length=1)
    descripcion: str = Field(min_length=1)
    categoria: CategoriaEvento
    tags: list[str] = Field(default_factory=list)
    modalidad: Modalidad
    ubicacion: UbicacionSchema = Field(default_factory=UbicacionSchema)
    link_virtual: str | None = None
    fecha_hora_inicio: datetime
    fecha_hora_fin: datetime
    cupo_maximo: int | None = Field(default=None, ge=0)
    visibilidad: Visibilidad = Visibilidad.PRIVADO
    requiere_verificacion_documento: bool = False
    es_pagado: bool = False
    precio_simulado: float | None = None
    moneda: str | None = None
    imagen_banner_url: str | None = None
    formulario_asistencia_campos: list[CampoFormularioSchema] = Field(default_factory=list)


class UpdateEventRequest(BaseModel):
    titulo: str | None = None
    descripcion: str | None = None
    categoria: CategoriaEvento | None = None
    tags: list[str] | None = None
    modalidad: Modalidad | None = None
    ubicacion: UbicacionSchema | None = None
    link_virtual: str | None = None
    fecha_hora_inicio: datetime | None = None
    fecha_hora_fin: datetime | None = None
    cupo_maximo: int | None = Field(default=None, ge=0)
    visibilidad: Visibilidad | None = None
    requiere_verificacion_documento: bool | None = None
    es_pagado: bool | None = None
    precio_simulado: float | None = None
    moneda: str | None = None
    imagen_banner_url: str | None = None
    formulario_asistencia_campos: list[CampoFormularioSchema] | None = None


class EventPublic(BaseModel):
    id: str
    institucion_id: str
    creado_por: str
    titulo: str
    descripcion: str
    categoria: CategoriaEvento
    tags: list[str]
    modalidad: Modalidad
    ubicacion: UbicacionSchema
    link_virtual: str | None
    fecha_hora_inicio: datetime
    fecha_hora_fin: datetime
    cupo_maximo: int | None
    inscritos_actuales: int
    en_espera_actual: int
    visibilidad: Visibilidad
    requiere_verificacion_documento: bool
    es_pagado: bool
    precio_simulado: float | None
    moneda: str | None
    imagen_banner_url: str | None
    formulario_asistencia_campos: list[CampoFormularioSchema]
    estado: EstadoEvento
    motivo_cancelacion: str | None
    calificacion_promedio: float
    total_resenas: int
    created_at: datetime
    updated_at: datetime

    @classmethod
    def from_event(cls, event) -> "EventPublic":
        return cls(
            id=str(event.id),
            institucion_id=str(event.institucion_id),
            creado_por=str(event.creado_por),
            titulo=event.titulo,
            descripcion=event.descripcion,
            categoria=event.categoria,
            tags=event.tags,
            modalidad=event.modalidad,
            ubicacion=UbicacionSchema(**event.ubicacion.model_dump()),
            link_virtual=event.link_virtual,
            fecha_hora_inicio=event.fecha_hora_inicio,
            fecha_hora_fin=event.fecha_hora_fin,
            cupo_maximo=event.cupo_maximo,
            inscritos_actuales=event.inscritos_actuales,
            en_espera_actual=event.en_espera_actual,
            visibilidad=event.visibilidad,
            requiere_verificacion_documento=event.requiere_verificacion_documento,
            es_pagado=event.es_pagado,
            precio_simulado=event.precio_simulado,
            moneda=event.moneda,
            imagen_banner_url=event.imagen_banner_url,
            formulario_asistencia_campos=[
                CampoFormularioSchema(**c.model_dump()) for c in event.formulario_asistencia_campos
            ],
            estado=event.estado,
            motivo_cancelacion=event.motivo_cancelacion,
            calificacion_promedio=event.calificacion_promedio,
            total_resenas=event.total_resenas,
            created_at=event.created_at,
            updated_at=event.updated_at,
        )


class EventMapItem(BaseModel):
    """`GET /events/map` — api.md: "solo campos de geolocalización + resumen"."""

    id: str
    titulo: str
    categoria: CategoriaEvento
    estado: EstadoEvento
    es_pagado: bool
    fecha_hora_inicio: datetime
    ubicacion: UbicacionSchema

    @classmethod
    def from_event(cls, event) -> "EventMapItem":
        return cls(
            id=str(event.id),
            titulo=event.titulo,
            categoria=event.categoria,
            estado=event.estado,
            es_pagado=event.es_pagado,
            fecha_hora_inicio=event.fecha_hora_inicio,
            ubicacion=UbicacionSchema(**event.ubicacion.model_dump()),
        )


class CancelEventRequest(BaseModel):
    motivo: str = Field(min_length=1)
