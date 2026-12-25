// Verifica la nueva ayuda de la interfaz de búsqueda.
export default async function run(page, ui) {

  const pasos = {}

  await page.goto('http://127.0.0.1:5000/ingreso', { waitUntil: 'domcontentloaded' })
  await page.fill('#nombre_completo', 'QA Guia')
  await page.click('button[type=submit]')
  await page.waitForLoadState('domcontentloaded')

  // Ayuda de operadores bajo el cuadro de texto.
  pasos.ayuda_operadores = await page.$$eval(
    '.campo-consulta .texto-ayuda',
    els => els.map(e => e.innerText.replace(/\s+/g, ' ').trim())
  )

  // Etiqueta y ayuda del selector.
  pasos.etiqueta_operador = await page.$eval(
    'label[for=operador]', e => e.innerText.trim()
  )

  pasos.ayuda_operador = await page.$$eval(
    '.campo-operador .texto-ayuda',
    els => els.map(e => e.innerText.replace(/\s+/g, ' ').trim())
  )

  // Búsqueda con operador escrito en el texto.
  await page.fill('#consulta', 'redes y neuronales')
  await page.click('button[type=submit]')
  await page.waitForLoadState('domcontentloaded')

  pasos.titulo_resultados = await page.textContent('.titulo-resultados')
  pasos.columnas = await page.$$eval('.titulo-columna', els =>
    els.map(e => e.innerText.replace(/\s+/g, ' ').trim())
  )

  await page.screenshot({ path: 'qa_busqueda_ayuda.png', fullPage: true })

  return pasos
}
