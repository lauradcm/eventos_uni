# Documentación — UniEventos

> Índice general de la documentación del proyecto **UniEventos**, desarrollado por **Laura Dayesari Carranza Marín** (código 202211310).
>
> Este set de documentos describe tanto el **plan original** del producto como el **estado real** de lo implementado tras las Fases 0-12 del [`roadmap.md`](roadmap.md) — toda divergencia entre ambos queda documentada explícitamente en cada archivo (secciones "Estado real" / "Discrepancias encontradas" / "Notas de implementación"), nunca oculta.

## Índice

| Documento | Contenido | Cuándo consultarlo |
|---|---|---|
| [`product/product.md`](product/product.md) | Visión, actores, casos de uso, módulos, vistas, flujos clave | Para entender **qué** hace la app y para quién |
| [`product/business-rules.md`](product/business-rules.md) | Las 12 reglas de negocio clave, con diagramas de flujo de la lógica real implementada | Antes de tocar cualquier `service` que implemente una regla de negocio |
| [`architecture/architecture.md`](architecture/architecture.md) | Diagramas de componentes, estructura de carpetas, decisiones técnicas clave (con cita al archivo real), flujo de autenticación | Para entender **cómo** está construido el sistema |
| [`architecture/database.md`](architecture/database.md) | Modelo de datos MongoDB completo — colecciones, campos, índices, diagrama ER | Al crear/modificar modelos o schemas |
| [`api/api.md`](api/api.md) | Contrato de los 37 endpoints REST, organizados por módulo, con diagramas de secuencia de los flujos más importantes | Al crear/modificar endpoints, o para integrar el frontend |
| [`design/design.md`](design/design.md) | Sistema de diseño visual — paleta, temas Hero/Claro, tipografía, componentes | Al implementar o revisar cualquier pantalla |
| [`roadmap.md`](roadmap.md) | Historial de las 13 fases del proyecto (0-12), con el estado real de cada una | Para saber qué está hecho y qué quedó como limitación conocida |
| [`../CLAUDE.md`](../CLAUDE.md) | Stack técnico, convenciones de código, estructura de carpetas, variables de entorno | Al configurar el entorno o tomar decisiones de arquitectura del día a día |
| [`../README.md`](../README.md) | Cómo levantar el proyecto localmente | Para correr el proyecto por primera vez |

## Cómo se relacionan estos documentos

```mermaid
flowchart TD
    PRODUCT["product/product.md<br/>fuente de verdad FUNCIONAL"]
    RULES["product/business-rules.md<br/>reglas de negocio + diagramas"]
    DATABASE["architecture/database.md<br/>fuente de verdad de MODELO DE DATOS"]
    API["api/api.md<br/>contrato de ENDPOINTS"]
    ARCH["architecture/architecture.md<br/>fuente de verdad de ARQUITECTURA"]
    DESIGN["design/design.md<br/>fuente de verdad de LOOK & FEEL"]
    CLAUDE["../CLAUDE.md<br/>convenciones tecnicas del dia a dia"]
    CODE["Codigo real<br/>backend/ y mobile/"]

    PRODUCT --> RULES
    PRODUCT -->|"traduce reglas a"| DATABASE
    PRODUCT -->|"traduce casos de uso a"| API
    PRODUCT -->|"traduce vistas a"| DESIGN
    DATABASE -->|"modelo exacto para"| CODE
    API -->|"contrato exacto para"| CODE
    ARCH -->|"decisiones tecnicas para"| CODE
    DESIGN -->|"tokens visuales para"| CODE
    CLAUDE -->|"convenciones para"| CODE
    CODE -.->|"verificado contra, Fase 12"| DATABASE
    CODE -.->|"verificado contra, Fase 12"| API
```

En caso de conflicto: `product.md` manda sobre reglas de negocio, `database.md` manda sobre modelo de datos, `CLAUDE.md` manda sobre arquitectura/convenciones técnicas del día a día (con el detalle ampliado en `architecture.md`).

## Estado del proyecto

Fases 0-12 completas — ver [`roadmap.md`](roadmap.md) para el detalle fase por fase. Resumen de mocks activos a propósito (ninguno es un error, todos están documentados como tal en el código con comentarios `# MOCK:`):

- **OCR** (`OCR_MODE=mock`) — fuzzy-match de texto plano; el camino real con Tesseract existe en código pero no se activó.
- **Email** (OTP) — se imprime en logs, no se envía correo real.
- **Pagos** — checkout simulado, sin pasarela real (fuera de alcance por diseño).
- **Almacenamiento de imágenes** — local (`backend/uploads/`), no S3/Cloudinary todavía.
