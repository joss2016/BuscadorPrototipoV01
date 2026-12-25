# LÉEME — Diagramas draw.io (diagrams.net)

**Fecha y hora de elaboración:** 14/12/2026 18:53:14
**Versión documentada:** PrototipoBuscador_Spritv1.0
**Formato de los archivos:** `.drawio` (mxGraph / mxfile)

## Qué contiene esta carpeta

| Archivo | Diagrama |
|---|---|
| `01_casos_de_uso.drawio` | Casos de uso con actores, casos, `<<incluye>>` y `<<extiende>>`. |
| `13_entidad_relacion.drawio` | Entidad-Relación con las 10 tablas y sus cardinalidades. |

## Cómo abrir

### Opción A: Visual Studio Code (recomendada)

1. Instale la extensión **Draw.io Integration**
   (hediet.vscode-drawio).
2. Abra el archivo `.drawio` directamente; se editará en un lienzo integrado.

### Opción B: Web

1. Abra https://app.diagrams.net
2. **Archivo → Abrir desde → Dispositivo** y seleccione el `.drawio`.

### Opción C: Escritorio

Descargue la aplicación de escritorio de draw.io
(https://github.com/jgraph/drawio-desktop/releases) y abra el archivo.

## Exportar como imagen

En draw.io: **Archivo → Exportar como → PNG / SVG / PDF**.

Para la tesis se recomienda **SVG** o **PNG con escala 2x**.

## Intercambio con otras herramientas

- Los archivos `.drawio` son XML (`mxfile`): se pueden versionar en Git.
- Para pasar a PlantUML o Mermaid no hay conversión automática; use los
  archivos equivalentes de `../Plantuml/` y `../Mermaid/`.
- Para XMI use `../xmi/`.
