"""Enums centralizados — ver DATABASE.md sección 13. Backend y frontend deben coincidir."""

from enum import StrEnum


class TipoUsuario(StrEnum):
    PUBLICO = "publico"
    UNIVERSITARIO = "universitario"


class Rol(StrEnum):
    ESTUDIANTE = "estudiante"
    DOCENTE = "docente"
    STAFF_INSTITUCION = "staff_institucion"
    ADMIN_INSTITUCION = "admin_institucion"
    SUPER_ADMIN = "super_admin"


class DocumentoVerificado(StrEnum):
    PENDIENTE = "pendiente"
    VERIFICADO = "verificado"
    RECHAZADO = "rechazado"
    NO_APLICA = "no_aplica"


class EstadoCuenta(StrEnum):
    ACTIVO = "activo"
    SUSPENDIDO = "suspendido"
    ELIMINADO = "eliminado"


class EstadoAprobacion(StrEnum):
    PENDIENTE = "pendiente"
    APROBADO = "aprobado"
    RECHAZADO = "rechazado"
    SUSPENDIDO = "suspendido"


class TipoVerificationCode(StrEnum):
    VERIFICACION_CORREO = "verificacion_correo"
    RECUPERACION_PASSWORD = "recuperacion_password"


class TipoInstitucion(StrEnum):
    UNIVERSIDAD = "universidad"
    INSTITUTO = "instituto"
    EMPRESA = "empresa"
    ORGANIZACION_ESTUDIANTIL = "organizacion_estudiantil"
    OTRO = "otro"


class EstadoActivo(StrEnum):
    """Soft-delete genérico — ver DATABASE.md sección 14, consideración #4."""

    ACTIVO = "activo"
    ELIMINADO = "eliminado"


class PermisoStaff(StrEnum):
    CREAR_EVENTOS = "crear_eventos"
    GESTIONAR_ASISTENCIA = "gestionar_asistencia"
    VER_REPORTES = "ver_reportes"
    GESTIONAR_USUARIOS = "gestionar_usuarios"


class TipoDocumento(StrEnum):
    CARNET_UNIVERSITARIO = "carnet_universitario"
    DNI = "dni"


class ResultadoVerificacion(StrEnum):
    APROBADO_AUTOMATICO = "aprobado_automatico"
    RECHAZADO_AUTOMATICO = "rechazado_automatico"
    PENDIENTE_REVISION = "pendiente_revision"
    APROBADO_MANUAL = "aprobado_manual"
    RECHAZADO_MANUAL = "rechazado_manual"
