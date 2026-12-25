# LÉEME — Documentación técnica en Markdown

**Fecha y hora de elaboración:** 14/12/2026 18:53:14
**Versión documentada:** PrototipoBuscador_Spritv1.0
**Formato de los archivos:** `.md` (Markdown)

## Qué contiene esta carpeta

| Archivo | Contenido |
|---|---|
| `diccionario_de_datos.md` | Diccionario de datos completo: 10 tablas, columnas, tipos, restricciones, claves, índices y reglas de integridad. |
| `documentacion_tecnica.md` | Documentación técnica: arquitectura, módulos, catálogo de rutas, reglas de negocio y verificación. |
| `indice_diagramas.md` | Índice cruzado de los 17 diagramas y en qué formatos están disponibles. |

## Cómo visualizarlos

### Visual Studio Code

1. Abra el archivo `.md` en VS Code.
2. Pulse **Ctrl+Shift+V** (o el ícono de vista previa) para verlo renderizado.
3. Para exportar a HTML/PDF instale la extensión **Markdown PDF**
   (yzane.markdown-pdf): Ctrl+Shift+P → "Markdown PDF: Export (pdf)".

### Otras herramientas

- **GitHub/GitLab**: se renderizan automáticamente al subirlos.
- **Typora**, **Obsidian**, **Pandoc**: abren y exportan Markdown a PDF/HTML.
  Con Pandoc:
  ```bash
  pandoc diccionario_de_datos.md -o diccionario_de_datos.pdf
  ```

## Notas

- Los archivos están en UTF-8 y en español.
- El diccionario de datos se generó a partir del esquema real de PostgreSQL.
- Si usa tablas en Markdown, la vista previa de VS Code las muestra
  correctamente.
