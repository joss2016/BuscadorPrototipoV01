# Carpeta de documentación de la tesis (material de consulta)

Esta carpeta está pensada para guardar el material de referencia de la
tesis que **no forma parte del código del prototipo**:

- El documento de la tesis (borradores, capítulos).
- Artículos y papers sobre Booleano, TF-IDF y BM25.
- Referencias bibliográficas.
- Normativas y reglamentos de la UMSA.
- Listados y datos de origen que no deben versionarse.

## ¿Por qué existe?

Para que el asistente (o cualquier persona) pueda consultar estos
documentos al trabajar en el proyecto, sin mezclarlos con el código.

## ¿Qué NO se guarda aquí?

Los documentos se **excluyen del repositorio** por `.gitignore`:
contienen material sensible, pesado o con derechos de autor, y no
aportan al código.

## Contenido que sí conviene versionar

- Este README.
- Plantillas pequeñas o ejemplos de texto que se citan en el código.

## Cómo usar

1. Crea la carpeta `doc_tesis/` en la raíz del proyecto (si no existe).
2. Coloca dentro los archivos:
   - `tesis.pdf` o los capítulos en Word/PDF.
   - `referencias/` con los papers.
   - `normativa/` con reglamentos.
3. No hace falta hacer `git add`: la carpeta está ignorada.

## Flujo sugerido

Cuando necesites que se revise algo contra la tesis, indica el archivo
concreto (por ejemplo: `doc_tesis/tesis_capitulo3.pdf`). Es más eficaz
que referenciar la carpeta completa.
