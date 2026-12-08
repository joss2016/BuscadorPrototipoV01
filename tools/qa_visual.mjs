// Verificación visual del prototipo: ingreso -> búsqueda -> resultado.
export default async function run(page, ui) {

  const pasos = {}

  // Paso 1: formulario de ingreso.
  await page.goto('http://127.0.0.1:5000/ingreso', { waitUntil: 'domcontentloaded' })
  pasos.titulo_ingreso = await page.title()
  pasos.campos = await page.$$eval('form input', els =>
    els.map(e => ({ name: e.name, tipo: e.type, placeholder: e.placeholder }))
  )
  await page.screenshot({ path: 'qa_ingreso.png', fullPage: true })

  // Paso 2: ingresar con datos registrados.
  await page.fill('#nombre_completo', 'Estudiante QA')
  await page.fill('#correo_electronico', 'qa@umsa.bo')
  await page.fill('#numero_celular', '71234567')
  await page.click('button[type=submit]')
  await page.waitForLoadState('domcontentloaded')

  pasos.url_tras_ingreso = page.url()
  pasos.usuario_visible = await page.textContent('.usuario-identificador')

  // Paso 3: página de búsqueda vacía.
  await page.screenshot({ path: 'qa_busqueda_inicial.png', fullPage: true })

  // Paso 4: consulta sin documentos.
  await page.fill('#consulta', 'sistemas de información geográfica')
  await page.click('button[type=submit]')
  await page.waitForLoadState('domcontentloaded')

  pasos.columnas = await page.$$eval('.titulo-columna', els => els.map(e => e.innerText.trim()))
  pasos.mensajes_vacios = await page.$$eval('.mensaje-columna-vacia', els => els.map(e => e.innerText.trim()))
  pasos.aviso_repositorio = await page.$$eval('.mensaje-informacion', els => els.map(e => e.innerText.trim()))
  pasos.consulta_resaltada = await page.textContent('.consulta-resaltada')
  await page.screenshot({ path: 'qa_busqueda_resultados.png', fullPage: true })

  return pasos
}
