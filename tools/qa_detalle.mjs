// Captura de la página de detalle. Requiere que exista un documento.
export default async function run(page, ui) {

  const pasos = {}

  await page.goto('http://127.0.0.1:5000/ingreso', { waitUntil: 'domcontentloaded' })
  await page.fill('#nombre_completo', 'Docente QA')
  await page.click('button[type=submit]')
  await page.waitForLoadState('domcontentloaded')

  const idDocumento = process.env.ID_DOCUMENTO

  await page.goto(`http://127.0.0.1:5000/documento/${idDocumento}`, { waitUntil: 'domcontentloaded' })

  pasos.titulo = await page.title()
  pasos.titulo_documento = await page.textContent('.titulo-documento')
  pasos.metadatos = await page.$$eval('.tabla-detalle tr', filas =>
    filas.map(f => [f.querySelector('th').innerText.trim(), f.querySelector('td').innerText.trim()])
  )
  pasos.etiquetas = await page.$$eval('.etiqueta', els => els.map(e => e.innerText.trim()))
  pasos.botones = await page.$$eval('.panel-acciones button, .panel-acciones a.boton', els =>
    els.map(e => ({ texto: e.innerText.trim(), deshabilitado: e.disabled || e.getAttribute('aria-disabled') === 'true' }))
  )

  await page.screenshot({ path: 'qa_detalle.png', fullPage: true })

  return pasos
}
