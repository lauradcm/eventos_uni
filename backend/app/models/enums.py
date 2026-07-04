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


class CategoriaEvento(StrEnum):
    CONFERENCIA = "conferencia"
    SEMINARIO = "seminario"
    TALLER = "taller"
    HACKATHON = "hackathon"
    REUNION_RAMA_ESTUDIANTIL = "reunion_rama_estudiantil"
    EVENTO_INTERUNIVERSITARIO = "evento_interuniversitario"
    OTRO = "otro"


class Modalidad(StrEnum):
    PRESENCIAL = "presencial"
    VIRTUAL = "virtual"
    HIBRIDO = "hibrido"


class Visibilidad(StrEnum):
    PUBLICO = "publico"
    PRIVADO = "privado"


class EstadoEvento(StrEnum):
    BORRADOR = "borrador"
    PUBLICADO = "publicado"
    EN_CURSO = "en_curso"
    FINALIZADO = "finalizado"
    CANCELADO = "cancelado"


class TipoCampoFormulario(StrEnum):
    TEXTO = "texto"
    NUMERO = "numero"
    SELECCION = "seleccion"


class EstadoInscripcion(StrEnum):
    CONFIRMADO = "confirmado"
    EN_ESPERA = "en_espera"
    CANCELADO = "cancelado"


class EstadoAsistencia(StrEnum):
    PENDIENTE = "pendiente"
    ASISTIO = "asistio"
    NO_ASISTIO = "no_asistio"
    CANCELADO = "cancelado"


class MetodoValidacion(StrEnum):
    CODIGO = "codigo"
    MANUAL = "manual"


class EstadoPagoSimulado(StrEnum):
    PAGADO_SIMULADO = "pagado_simulado"
    FALLIDO_SIMULADO = "fallido_simulado"


class MetodoSimulado(StrEnum):
    TARJETA_SIMULADA = "tarjeta_simulada"
    BILLETERA_SIMULADA = "billetera_simulada"


class EstadoResena(StrEnum):
    ACTIVO = "activo"
    OCULTO_POR_MODERACION = "oculto_por_moderacion"
    ELIMINADO = "eliminado"


class TipoNotificacion(StrEnum):
    RECORDATORIO_EVENTO = "recordatorio_evento"
    CAMBIO_EVENTO = "cambio_evento"
    CANCELACION_EVENTO = "cancelacion_evento"
    CODIGO_HABILITADO = "codigo_habilitado"
    RESULTADO_VERIFICACION = "resultado_verificacion"
    PROMOCION_LISTA_ESPERA = "promocion_lista_espera"
    RESENA_DISPONIBLE = "resena_disponible"
    OTRO = "otro"


class ReferenciaTipo(StrEnum):
    EVENTO = "evento"
    INSTITUCION = "institucion"


class TipoEntidadReportada(StrEnum):
    EVENTO = "evento"
    RESENA = "resena"
    USUARIO = "usuario"
    INSTITUCION = "institucion"


class EstadoAbuseReport(StrEnum):
    PENDIENTE = "pendiente"
    REVISADO_VALIDO = "revisado_valido"
    REVISADO_INVALIDO = "revisado_invalido"
