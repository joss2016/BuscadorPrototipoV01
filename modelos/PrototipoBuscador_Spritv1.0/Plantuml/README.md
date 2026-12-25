# LÉEME — Diagramas PlantUML

**Fecha y hora de elaboración:** 14/12/2026 18:53:14
**Versión documentada:** PrototipoBuscador_Spritv1.0
**Formato de los archivos:** `.puml` (PlantUML)

## Qué contiene esta carpeta

17 diagramas del prototipo en formato PlantUML, con nombres de actores,
clases, métodos y mensajes en español:

| Archivo | Diagrama |
|---|---|
| `01_casos_de_uso.puml` | Casos de uso |
| `02_diagrama_de_clases.puml` | Clases |
| `03_secuencia_busqueda_comparativa.puml` | Secuencia: búsqueda comparativa |
| `04_secuencia_carga_pdf.puml` | Secuencia: carga de PDF y trabajo existente |
| `05_secuencia_guardar_documento.puml` | Secuencia: guardar / modificar documento |
| `06_secuencia_evaluacion_metricas.puml` | Secuencia: evaluación y métricas |
| `07_actividad_busqueda_booleana.puml` | Actividad: método Booleano |
| `08_actividad_carga_documento.puml` | Actividad: carga de documento |
| `09_actividad_importacion_excel.puml` | Actividad: importación Excel |
| `10_actividad_evaluacion_estadistica.puml` | Actividad: evaluación y estadística |
| `11_componentes.puml` | Componentes |
| `12_despliegue.puml` | Despliegue |
| `13_entidad_relacion.puml` | Entidad-Relación |
| `14_estados_documento.puml` | Estados del documento |
| `15_actividad_preprocesamiento.puml` | Actividad: preprocesamiento |
| `16_interfaces.puml` | Interfaces (pantallas y rutas) |
| `17_paquetes.puml` | Paquetes |

## Cómo visualizarlos

### Opción A: Visual Studio Code (recomendada)

1. Instale la extensión **PlantUML** (jebbs.plantuml).
2. Abra cualquier archivo `.puml` y pulse **Alt+D** para ver la vista previa.
3. Para exportar: **PlantUML: Export Current File Diagrams**
   (Ctrl+Shift+P) y elija PNG, SVG o PDF.

Requisitos opcionales para la extensión:
- Java 8+ instalado (para el renderizado local con Graphviz/PlantUML).
- Alternativamente, puede configurar un servidor PlantUML en línea en
  `plantuml.server` (`https://www.plantuml.com/plantuml`).

### Opción B: PlantUML jar

1. Descargue `plantuml.jar` de https://plantuml.com/download.
2. Ejecute:

```bash
java -jar plantuml.jar 01_casos_de_uso.puml
```

Genera `01_casos_de_uso.png` en la misma carpeta.

### Opción C: Web en línea

Pegue el contenido del `.puml` en https://www.plantuml.com/plantuml/uml y
descargue la imagen.

## Exportar como imagen para la tesis

- **PNG**: alta resolución (`-tpng -Sdpi=200`).
- **SVG**: ideal para el documento (escala sin perder calidad).
- **PDF**: `java -jar plantuml.jar -tpdf archivo.puml`.

## Notas de estilo

- Los diagramas usan colores institucionales (`#1F4E79`, `#EAF2FB`).
- Los actores y clases están en español, para el jurado.
- Para exportar todos de una vez: `java -jar plantuml.jar *.puml`.
