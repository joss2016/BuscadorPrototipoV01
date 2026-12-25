// Verificación visual del sprint 03: importación, duplicados, relevancia y métricas.
export default async function run(page, ui) {

  const pasos = {}

  // -------------------------------------------------------------------------
  // 1. Ingreso.
  // -------------------------------------------------------------------------
  await page.goto('http://127.0.0.1:5000/ingreso', { waitUntil: 'domcontentloaded' })
  await page.fill('#nombre_completo', 'Verificacion S3')
  await page.click('button[type=submit]')
  await page.waitForLoadState('domcontentloaded')

  // -------------------------------------------------------------------------
  // 2. Menú completo.
  // -------------------------------------------------------------------------
  pasos.menu = await page.$$eval('.cabecera-menu a', els =>
    els.map(e => e.innerText.trim())
  )

  // -------------------------------------------------------------------------
  // 3. Importar Excel.
  // -------------------------------------------------------------------------
  await page.goto('http://127.0.0.1:5000/documentos/importar', { waitUntil: 'domcontentloaded' })
  pasos.cabeceras_leyenda = await page.$$eval(
    '.tabla-cabeceras tbody tr td:first-child',
    els => els.map(e => e.innerText.trim())
  )

  await page.setInputFiles('#archivo_excel', 'storage/excel_de_prueba/listado_biblioteca.xlsx')
  await page.click('button[type=submit]')
  await page.waitForLoadState('domcontentloaded')

  pasos.resumen_importacion = await page.$$eval('.tarjeta-resumen', els =>
    els.map(e => e.innerText.replace(/\s+/g, ' ').trim())
  )
  pasos.secciones_resultado = await page.$$eval('.subtitulo-seccion', els =>
    els.map(e => e.innerText.trim())
  )

  await page.screenshot({ path: 'qa_importacion.png', fullPage: true })

  // -------------------------------------------------------------------------
  // 4. Lista de documentos con código.
  // -------------------------------------------------------------------------
  await page.goto('http://127.0.0.1:5000/documentos/', { waitUntil: 'domcontentloaded' })

  pasos.codigos_en_lista = await page.$$eval('.celda-codigo', els =>
    els.map(e => e.innerText.trim())
  )

  await page.screenshot({ path: 'qa_lista.png', fullPage: true })

  // -------------------------------------------------------------------------
  // 5. Búsqueda y evaluación de relevancia.
  // -------------------------------------------------------------------------
  await page.goto('http://127.0.0.1:5000/busqueda', { waitUntil: 'domcontentloaded' })
  await page.fill('#consulta', 'recuperación de información')
  await page.click('button[type=submit]')
  await page.waitForLoadState('domcontentloaded')

  pasos.id_consulta = await page.getAttribute('.boton-guardar-relevancia', 'data-id-consulta')

  // Evaluar el primer resultado de BM25.
  const controles = page.locator('.columna-bm25 .control-relevancia')
  await controles.first().fill('9')

  const botones = page.locator('.columna-bm25 .boton-guardar-relevancia')
  await botones.first().click()

  // Esperar la respuesta del servidor.
  await page.waitForFunction(() => {
    const boton = document.querySelector('.columna-bm25 .boton-guardar-relevancia')
    return boton && boton.textContent.trim() === 'Guardado'
  }, { timeout: 15000 })

  pasos.estado_juicio = await page.$eval('.columna-bm25 .estado-juicio', e => e.innerText.trim())
  pasos.contador_evaluados = await page.$eval('.contador-evaluados', e => e.innerText.trim())

  await page.screenshot({ path: 'qa_busqueda_evaluacion.png', fullPage: true })

  // -------------------------------------------------------------------------
  // 6. Panel de métricas.
  // -------------------------------------------------------------------------
  await page.goto('http://127.0.0.1:5000/evaluacion/metricas', { waitUntil: 'domcontentloaded' })

  pasos.panel_titulo = await page.title()
  pasos.promedios = await page.$$eval('.tabla-metricas tbody tr td', els =>
    els.slice(0, 5).map(e => e.innerText.replace(/\s+/g, ' ').trim())
  )
  pasos.barras_grafico = await page.locator('.grafico-comparativo rect').count()

  await page.screenshot({ path: 'qa_panel_metricas.png', fullPage: true })

  return pasos
}
