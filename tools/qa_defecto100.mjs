// Comprueba que la búsqueda muestre 100 por defecto y que no rompa nada.
export default async function run(page, ui) {

  const pasos = {}

  await page.goto('http://127.0.0.1:5000/ingreso', { waitUntil: 'domcontentloaded' })
  await page.fill('#nombre_completo', 'QA Defecto100')
  await page.click('button[type=submit]')
  await page.waitForLoadState('domcontentloaded')

  // Búsqueda SIN especificar tamaño: debe usar el predeterminado.
  await page.fill('#consulta', 'sistema')
  await page.click('button[type=submit]')
  await page.waitForLoadState('domcontentloaded')

  pasos.tamano_seleccionado = await page.$eval('#selector-tamano', e => e.value)
  pasos.paginacion_resumen = await page.textContent('.paginacion-resumen')
  pasos.resumen_totales = await page.textContent('.resumen-totales')
  pasos.resumen_repositorio = await page.textContent('.texto-repositorio')

  // Contar tarjetas reales en cada columna (debe haber hasta 100).
  pasos.tarjetas_booleano = await page.locator('.columna-booleano .tarjeta-resultado').count()
  pasos.tarjetas_tfidf = await page.locator('.columna-tfidf .tarjeta-resultado').count()
  pasos.tarjetas_bm25 = await page.locator('.columna-bm25 .tarjeta-resultado').count()

  // Medir si la página carga en un tiempo razonable.
  const inicio = Date.now()
  await page.reload({ waitUntil: 'domcontentloaded' })
  pasos.tiempo_recarga_ms = Date.now() - inicio

  await page.screenshot({ path: 'qa_defecto100.png', fullPage: true })

  return pasos
}
