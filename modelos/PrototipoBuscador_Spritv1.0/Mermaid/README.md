# LÉEME — Diagramas Mermaid

**Fecha y hora de elaboración:** 14/12/2026 18:53:14
**Versión documentada:** PrototipoBuscador_Spritv1.0
**Formato de los archivos:** `.mmd` (Mermaid)

## Qué contiene esta carpeta

Los mismos 17 diagramas de PlantUML, en formato Mermaid, con la extensión
`.mmd`:

| Archivo | Diagrama |
|---|---|
| `01_casos_de_uso.mmd` | Casos de uso (aproximación con flowchart) |
| `02_diagrama_de_clases.mmd` | Clases |
| `03_secuencia_busqueda_comparativa.mmd` | Secuencia: búsqueda comparativa |
| `04_secuencia_carga_pdf.mmd` | Secuencia: carga de PDF |
| `05_secuencia_guardar_documento.mmd` | Secuencia: guardar / modificar |
| `06_secuencia_evaluacion_metricas.mmd` | Secuencia: evaluación y métricas |
| `07_actividad_busqueda_booleana.mmd` | Actividad: método Booleano |
| `08_actividad_carga_documento.mmd` | Actividad: carga de documento |
| `09_actividad_importacion_excel.mmd` | Actividad: importación Excel |
| `10_actividad_evaluacion_estadistica.mmd` | Actividad: evaluación y estadística |
| `11_componentes.mmd` | Componentes |
| `12_despliegue.mmd` | Despliegue |
| `13_entidad_relacion.mmd` | Entidad-Relación |
| `14_estados_documento.mmd` | Estados del documento |
| `15_actividad_preprocesamiento.mmd` | Actividad: preprocesamiento |
| `16_interfaces.mmd` | Interfaces |
| `17_paquetes.mmd` | Paquetes |

## Cómo visualizarlos

### Opción A: Visual Studio Code (recomendada)

1. Instale la extensión **Mermaid Preview** (vstirbu.vscode-mermaid-preview)
   o **Markdown Preview Mermaid Support** (bierner.markdown-mermaid).
2. Abra el archivo `.mmd` y pulse **Ctrl+Shift+P →
   "Mermaid Preview: Preview Mermaid"** para verlo.
3. Si usa Markdown Preview Mermaid Support, escriba un bloque:

   ````markdown
   ```mermaid
   <!-- aquí el contenido del .mmd -->
   ```
   ````

   y abra la vista previa Markdown (Ctrl+Shift+V).

### Opción B: Web en línea

Pegue el contenido en https://mermaid.live y descargue la imagen (PNG/SVG)
desde el botón **Actions → Download**.

### Opción C: Herramienta de línea de comandos

Instale Node.js y ejecute:

```bash
npm install -g @mermaid-js/mermaid-cli
mmdc -i 01_casos_de_uso.mmd -o 01_casos_de_uso.png
```

Para SVG: `-o 01_casos_de_uso.svg`. Para todos los archivos:

```bash
mmdc -i 01_casos_de_uso.mmd -o 01.png
```

## Notas

- Mermaid no tiene un tipo nativo "casos de uso": el diagrama `01` se representa
  con `flowchart` y etiquetas de actores; para la versión formal de casos de uso,
  use PlantUML o XMI.
- Mermaid sí tiene `classDiagram`, `sequenceDiagram`, `stateDiagram-v2`,
  `erDiagram` y `flowchart`, que cubren el resto de los diagramas.
- El archivo `.mmd` contiene el diagrama sin los delimitadores ```` ```mermaid ````;
  agregue esos delimitadores si lo incrusta dentro de un Markdown.
