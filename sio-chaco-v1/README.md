# SIO — Sistema de Indicadores Oficiales del Chaco

Instalación: crear repositorio independiente `sio-chaco` en GitHub, rama main. Extraer el ZIP y subir **el contenido**, no la carpeta que Windows crea al extraer: `public`, `scripts`, `README.md`, `ACTIVAR-AUTOMATIZACION.txt`. Si `.github` no aparece en GitHub, crear `.github/workflows/sio-sync.yml` en la raíz y pegar el contenido del TXT. No mover `public` ni `scripts` dentro de otra carpeta.

Cloudflare Pages: Framework None, Build command vacío, Build output directory `public`, Root directory vacío. No usar Worker, D1 ni Apps Script. Conectar rama main. La automatización se activa al crear el YAML y después diariamente a las 09:17 Argentina. Los datos se guardan en GitHub. Si Pages no despliega el commit generado por Actions, crear un Deploy Hook de main y guardar su URL como secret `CF_DEPLOY_HOOK` en GitHub (solo si es necesario). No publicar ese enlace.

## Cobertura inicial
190 observaciones: Censo 2022 (25 departamentos y provincia; población en viviendas particulares, agua, saneamiento, techo y piso; los totales de los 25 departamentos se verifican contra el cuadro provincial), síntesis censal (salud, educación, conectividad, gas), EPH Gran Resistencia (empleo 2026-Q2, pobreza e indigencia 2024-S2 a 2025-S2), SNEEP 2020–2024. La pobreza del primer semestre 2026 no se incluye hasta verificar la tabla primaria. No se incluyen cifras inventadas. El SNEEP no mide incidencia delictiva. Obras civiles recupera condiciones habitacionales e infraestructura sanitaria, no inventario de obras.

## Actualización
Cinco recolectores implementados: EPH empleo, EPH pobreza, SNIC provincial, IPC local y DEIS histórico. Aún no verificados en GitHub Actions real. Los extractores PDF exigen tabla, período y fila de Gran Resistencia inequívocos. Los CSV exigen campos específicos y filas únicas. Las series usan IDs oficiales. Ante un fallo se conservan los datos previos, se registra el error y la actualización parcial; si todos fallan se marca el workflow fallido tras guardar el estado. No se confunde una fecha de consulta con el período del indicador. Las fuentes de presupuesto, producción, datos provinciales adicionales y cifras municipales están pendientes de integración numérica; no se importan nombres de recursos como cifras. 

## Integración con el motor y SIC
`/data/indicators.json`: schema_version, tool, items; cada registro conserva id, indicador, tema, territorio, nivel, periodo, valor, unidad, universo, fuente, URL, notas. Las tasas derivadas incluyen numerador y denominador. `/data/status.json`: checked_at, health, count, sources (estado, altas, cambios, último período, errores). `/data/sources.json`: cobertura de fuentes. El portal exporta los resultados completos filtrados en JSON y CSV. No hay API privada ni credenciales. El motor futuro podrá consultar el JSON público automáticamente.

Pruebas locales: `python scripts/test_sync.py`, `node --check public/app.js`. El script `seed.py` es solo para reproducir el catálogo inicial; no se ejecuta durante la actualización ni debe ejecutarse sobre el catálogo productivo.
