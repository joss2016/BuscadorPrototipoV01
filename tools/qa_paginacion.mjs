// Verifica la paginación y el botón de volver en el navegador real.
export default async function run(page, ui) {

  const pasos = {}

  // -------------------------------------------------------------------------
  // 1. Ingreso.
  // -------------------------------------------------------------------------
  await page.goto('http://127.0.0.1:5000/ingreso', { waitUntil: 'domcontentloaded' })
  await page.fill('#nombre_completo', 'QA Paginacion Visual')
  await page.click('button[type=submit]')
  await page.waitForLoadState('domcontentloaded')

  // -------------------------------------------------------------------------
  // 2. Búsqueda que produzca varias páginas.
  // -------------------------------------------------------------------------
  await page.goto('http://127.0.0.1:5000/busqueda', { waitUntil: 'domcontentloaded' })
  await page.fill('#consulta', 'sistema')
  await page.click('button[type=submit]')
  await page.waitForLoadState('domcontentloaded')

  pasos.resumen_totales = await page.textContent('.resumen-totales')
  pasos.paginacion_resumen = await page.textContent('.paginacion-resumen')

  pasos.botones_paginacion = await page.$$eval(
    '.paginacion-controles a, .paginacion-controles span',
    els => els.map(e => e.innerText.trim())
  )

  pasos.opciones_tamano = await page.$$eval(
    '#selector-tamano option', els => els.map(e => e.value)
  )

  pasos.opciones_ir_a_pagina = await page.$$eval(
    '#ir-a-pagina option', els => els.map(e => e.value)
  )

  await page.screenshot({ path: 'qa_paginacion_p1.png', fullPage: true })

  // -------------------------------------------------------------------------
  // 3. Ir a la página 2.
  //
  // Se busca por el parámetro href, no por el texto: el texto del botón
  // tiene espacios de la indentación del HTML.
  // -------------------------------------------------------------------------
  const enlacePagina2 = page.locator('.paginacion-controles a[href*="pagina=2"]').first()
  await enlacePagina2.click()
  await page.waitForLoadState('domcontentloaded')

  pasos.paginacion_resumen_p2 = await page.textContent('.paginacion-resumen')
  pasos.url_p2 = page.url()

  // Primer resultado de la página 2 (debe diferir de la página 1).
  pasos.primer_titulo_p2 = await page.textContent(
    '.columna-bm25 .titulo-resultado a'
  )

  await page.screenshot({ path: 'qa_paginacion_p2.png', fullPage: true })

  // -------------------------------------------------------------------------
  // 4. Abrir el detalle en otra pestaña y volver.
  // -------------------------------------------------------------------------
  const enlaceDetalle = page.locator('.columna-bm25 .titulo-resultado a').first()
  const hrefDetalle = await enlaceDetalle.getAttribute('href')

  pasos.href_detalle = hrefDetalle

  // Verificar los parámetros del enlace.
  pasos.params_detalle = {
    tiene_pagina: hrefDetalle.includes('pagina=2'),
    tiene_tamano: hrefDetalle.includes('tamano='),
    tiene_operador: hrefDetalle.includes('operador='),
    tiene_metodo: hrefDetalle.includes('metodo=BM25')
  }

  // Abrir el detalle en la misma página para verificar el botón.
  await page.goto('http://127.0.0.1:5000' + hrefDetalle, { waitUntil: 'domcontentloaded' })

  pasos.hay_boton_volver = await page.locator('.boton-volver').count()
  pasos.texto_contexto = await page.textContent('.contexto-detalle')
  pasos.texto_volver = await page.textContent('.boton-volver')

  await page.screenshot({ path: 'qa_detalle_volver.png', fullPage: true })

  // -------------------------------------------------------------------------
  // 5. Pulsar volver y comprobar que regresa a la página 2.
  // -------------------------------------------------------------------------
  await page.click('.boton-volver')
  await page.waitForLoadState('domcontentloaded')

  pasos.url_tras_volver = page.url()
  pasos.resumen_tras_volver = await page.textContent('.paginacion-resumen')

  pasos.regreso_a_pagina_2 = (
    pasos.url_tras_volver.includes('pagina=2') &&
    pasos.resumen_tras_volver.includes('Página 2')
  )

  // -------------------------------------------------------------------------
  // 6. Cambiar el tamaño a 50.
  // -------------------------------------------------------------------------
  await page.selectOption('#selector-tamano', '50')
  await page.waitForLoadState('domcontentloaded')

  pasos.resumen_con_50 = await page.textContent('.paginacion-resumen')
  pasos.muestra_selector_50 = await page.$eval('#selector-tamano', e => e.value)

  return pasos
}
