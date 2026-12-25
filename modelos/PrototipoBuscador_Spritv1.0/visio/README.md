# LÉEME — Modelo relacional para Visio / Visual Paradigm (formato ENT)

**Fecha y hora de elaboración:** 14/12/2026 18:53:14
**Versión documentada:** PrototipoBuscador_Spritv1.0
**Formato de los archivos:** `.ent` (Entity, SQL Server Profiler)

## Qué contiene esta carpeta

| Archivo | Contenido |
|---|---|
| `13_entidad_relacion.ent` | Modelo Entidad-Relación con las 10 tablas, columnas y 13 relaciones. |

## Para qué sirve

El formato `.ent` es un XML de entidades y relaciones reconocido por:

- **Visual Paradigm**: File → Import → SQL Server Profiler (`.ent`).
- **SQL Server Management Studio**: como modelo de base de datos.
- **Otros**: permite abrir el modelo y exportar a imagen.

## Alternativas para Visio

Microsoft Visio no importa XMI ni ENT de forma nativa, pero puede:

1. Importar un diagrama desde **draw.io** (exportando a VSDX desde draw.io
   Desktop) o desde **PlantUML** (exportando SVG/PNG e insertándolo).
2. Usar el **Complemento de datos** o la herramienta de bases de datos de
   Visio para crear el diagrama a partir del esquema SQL.

Para la tesis, la vía más rápida es usar PlantUML/draw.io y exportar a SVG.

## Cómo regenerar el modelo en Visual Paradigm

1. Descargue Visual Paradigm Community Edition.
2. **File → Import → SQL Server Profiler** y seleccione el `.ent`.
3. Ajuste la disposición y exporte como PNG/SVG/PDF.

## Nota

El archivo `.ent` se construyó a partir del esquema real de PostgreSQL
(`documentos`, `personas`, `documento_personas`, `usuarios`,
`sesiones_usuario`, `consultas`, `resultados_busqueda`,
`juicios_relevancia`, `metricas_evaluacion`, `importaciones_excel`).
