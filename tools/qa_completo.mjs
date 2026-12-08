// Verificación visual completa: menú, búsqueda real, formulario de carga y lista.
export default async function run(page, ui) {

  const pasos = {}

  // -------------------------------------------------------------------------
  // 1. Ingreso.
  // -------------------------------------------------------------------------
  await page.goto('http://127.0.0.1:5000/ingreso', { waitUntil: 'domcontentloaded' })
  await page.fill('#nombre_completo', 'Verificacion QA')
  await page.click('button[type=submit]')
  await page.waitForLoadState('domcontentloaded')

  // -------------------------------------------------------------------------
  // 2. Menú superior con "Agregar trabajo".
  // -------------------------------------------------------------------------
  pasos.menu = await page.$$eval('.cabecera-menu a', els =>
    els.map(e => ({ texto: e.innerText.trim(), href: e.getAttribute('href') }))
  )

  // -------------------------------------------------------------------------
  // 3. Búsqueda real.
  // -------------------------------------------------------------------------
  await page.fill('#consulta', 'recuperación de información')
  await page.click('button[type=submit]')
  await page.waitForLoadState('domcontentloaded')

  pasos.columnas = await page.$$eval('.titulo-columna', els =>
    els.map(e => e.innerText.replace(/\s+/g, ' ').trim())
  )

  pasos.titulos_booleano = await page.$$eval(
    '.columna-booleano .titulo-resultado a', els => els.map(e => e.innerText.trim())
  )
  pasos.titulos_tfidf = await page.$$eval(
    '.columna-tfidf .titulo-resultado a', els => els.map(e => e.innerText.trim())
  )
  pasos.titulos_bm25 = await page.$$eval(
    '.columna-bm25 .titulo-resultado a', els => els.map(e => e.innerText.trim())
  )

  pasos.puntajes = await page.$$eval('.columna-bm25 .puntaje-resultado', els =>
    els.map(e => e.innerText.replace(/\s+/g, ' ').trim())
  )

  pasos.resumen_ejecucion = await page.textContent('.resumen-ejecucion')

  pasos.abre_en_pestana_nueva = await page.$$eval(
    '.titulo-resultado a', els =>
      els.every(a => a.getAttribute('target') === '_blank')
  )

  await page.screenshot({ path: 'qa_busqueda_real.png', fullPage: true })

  // -------------------------------------------------------------------------
  // 4. Formulario de carga.
  // -------------------------------------------------------------------------
  await page.goto('http://127.0.0.1:5000/documentos/nuevo', { waitUntil: 'domcontentloaded' })

  pasos.formulario_titulo = await page.title()
  pasos.tiene_file_input = await page.$eval('#archivo_pdf', e => e.type)
  pasos.campos = await page.$$eval(
    '#formulario-documento input[name], #formulario-documento textarea[name], #formulario-documento select[name]',
    els => els.map(e => e.name)
  )
  pasos.botones_finales = await page.$$eval('.acciones-finales button', els =>
    els.map(e => ({ texto: e.innerText.trim(), tipo: e.type, deshabilitado: e.disabled }))
  )
  pasos.texto_combinado_es_solo_lectura = await page.$eval(
    '#texto_busqueda_combinado', e => e.readOnly
  )

  await page.screenshot({ path: 'qa_formulario_carga.png', fullPage: true })

  // -------------------------------------------------------------------------
  // 5. Lista de documentos.
  // -------------------------------------------------------------------------
  await page.goto('http://127.0.0.1:5000/documentos/', { waitUntil: 'domcontentloaded' })

  pasos.filas_lista = await page.$$eval('.tabla-listado tbody tr', filas =>
    filas.map(f => f.querySelectorAll('td')[0].innerText.trim())
  )

  await page.screenshot({ path: 'qa_lista_documentos.png', fullPage: true })

  return pasos
}
