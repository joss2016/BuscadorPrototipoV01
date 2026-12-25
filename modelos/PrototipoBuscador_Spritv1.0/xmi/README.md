# LÉEME — Modelos XMI (intercambio UML)

**Fecha y hora de elaboración:** 14/12/2026 18:53:14
**Versión documentada:** PrototipoBuscador_Spritv1.0
**Formato de los archivos:** `.xmi` (XML Metadata Interchange 2.5 / UML 2.5)

## Qué contiene esta carpeta

| Archivo | Modelo |
|---|---|
| `01_casos_de_uso.xmi` | Casos de uso: actores, casos, asociaciones, `<<include>>` y `<<extend>>`. |
| `02_diagrama_de_clases.xmi` | Clases: capas de búsqueda, documentos, evaluación y modelo de datos, con atributos, operaciones, herencia y relaciones. |

## Para qué sirve el formato XMI

XMI es el formato estándar de intercambio de modelos UML entre herramientas
(Oracle/OMG). Con estos archivos puede abrir y editar los modelos en
programas de modelado, y estos a su vez pueden exportar a imágenes o
documentos.

## Herramientas donde importar XMI

| Herramienta | Cómo importar | Notas |
|---|---|---|
| **StarUML** | Archivo → Import → XMI | Multiplataforma, licencia gratuita de evaluación. |
| **Visual Paradigm** | Proyecto → Import → XMI | Versión Community gratuita. |
| **Enterprise Architect** | Project → Import → XMI | Versión Trial. |
| **Papyrus** (Eclipse) | Import → XMI | Open source, más pesado. |
| **Modelio** | File → Import → XMI | Open source. |
| **draw.io** | No importa XMI directamente | Use los archivos `../drawio/`. |

## Procedimiento sugerido (por ejemplo, con StarUML)

1. Descargue e instale StarUML (https://staruml.io).
2. **Archivo → Import → XMI** y seleccione `01_casos_de_uso.xmi`.
3. Abra el diagrama generado y ajuste la disposición (el XMI guarda el modelo,
   no siempre las coordenadas visuales).
4. **Exportar**: File → Export Diagram → PNG/SVG/PDF.

## Alternativa rápida: Visual Studio Code

Instale la extensión **PlantUML** y use los `.puml` de `../Plantuml/` (más
cómodos para exportar imágenes). XMI es el formato de intercambio con
herramientas de modelado.

## Validación

Los archivos son XML bien formado, con espacio de nombres `uml` y `xmi` de la
OMG (UML 2.5 y XMI 20131001). Pueden abrirse en un editor de texto o en un
validador XML.

## Limitación

El archivo XMI contiene el modelo semántico (actores, casos, clases,
atributos, operaciones, asociaciones). Algunas herramientas no reconstruyen
automáticamente la disposición del diagrama; deberá ordenar los elementos en
la herramienta antes de exportar la imagen.
