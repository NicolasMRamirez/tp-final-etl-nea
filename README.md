# Pipeline ETL de exportaciones del NEA (1993–2024)

Trabajo Práctico Integrador — Unidad II, Fundamentos de la Programación.
Diplomatura Universitaria en Data Analytics e Inteligencia Artificial Aplicada (UNNE).

## Qué hace este pipeline

El programa construye un dataset analítico sobre las exportaciones de las cuatro provincias del Nordeste Argentino —Chaco, Corrientes, Formosa y Misiones— desglosadas por país de destino, entre 1993 y 2024. El proceso se organiza en tres etapas independientes:

1. **Extract** (`src/extract.py`): consulta la API de Series de Tiempo de datos.gob.ar y guarda las respuestas sin modificar en `data/raw/`.
2. **Transform** (`src/transform.py`): convierte los datos de formato ancho a largo, descarta los valores nulos y el total provincial (que no es un destino), y deriva nuevas variables: región geoeconómica del destino, década, participación porcentual, variación interanual y ranking de destinos por provincia y año. Por último, incorpora mediante un *LEFT JOIN* el rubro principal exportado y el peso de los productos primarios.
3. **Load** (`src/load.py`): ejecuta controles de calidad y genera las salidas finales. Cuatro controles son críticos y detienen el proceso si fallan (cantidad mínima de filas, esquema de 13 columnas, unicidad de la clave provincia–año–destino y valores dentro de un rango plausible); un quinto, de cobertura de nulos, solo emite una advertencia.

`src/main.py` orquesta las tres etapas, y `config.py` concentra los parámetros (IDs de series, rutas y mapeos), separados de la lógica.

### Salidas

| Archivo | Contenido |
|---|---|
| `data/processed/exportaciones_nea.csv` | Dataset final: 13 columnas; 1.408 filas teóricas (4 provincias × 11 destinos × 32 años), 1.152 con los datos publicados actualmente (ver *Limitación de los datos*) |
| `data/processed/resumen.json` | Ficha técnica: fuente, período, cantidad de filas, estadísticas básicas y resultado de los controles de calidad |
| `logs/pipeline.log` | Una línea por cada ejecución del pipeline |

## Instalación y ejecución

**Requisitos:** Python 3.8 o superior. El proyecto usa solo la biblioteca estándar, por lo que no hace falta instalar dependencias.

```bash
git clone https://github.com/NicolasMRamirez/tp-final-etl-nea.git
cd tp-final-etl-nea
python --version                   # verificar 3.8+
python src/main.py                 # ejecuta el pipeline completo (requiere internet)
python src/main.py --sin-internet  # reutiliza los datos ya descargados en data/raw/
python tests/test_transform.py     # corre los tests de las transformaciones
```

> En algunos sistemas el comando es `python3` o `py` en lugar de `python`.

Los datos crudos y procesados no se versionan: se regeneran al ejecutar el pipeline.

### Decisiones de diseño

- **Nulos:** las observaciones que el INDEC publica sin valor se omiten; no se imputan ceros. Las divisiones con denominador nulo o igual a cero devuelven un valor vacío en lugar de interrumpir el pipeline.
- **Ranking:** se calcula dentro de cada grupo (provincia, año). La categoría *Resto* agrupa a todos los países no desagregados, por lo que no es comparable con un destino individual: queda fuera del ranking (`ranking_destino` vacío y `es_top3 = False`). Los empates se resuelven por orden alfabético, de modo que dos ejecuciones producen exactamente el mismo CSV.
- **Variación interanual:** compara cada valor con el año anterior de la misma serie (provincia y destino), no con la fila anterior.
- **Join con rubros:** es un *LEFT JOIN* por la clave compuesta (provincia, año), de modo que ninguna fila se pierde.
- **Tests:** `tests/test_transform.py` incluye los 17 casos de la cátedra y 3 propios (entrada vacía, empate en el ranking y exclusión de *Resto*).

## Fuente de los datos

- **Organismo productor:** Instituto Nacional de Estadística y Censos (INDEC).
- **Acceso:** [API de Series de Tiempo](https://apis.datos.gob.ar/series/api/) del portal de datos abiertos del Estado argentino ([datos.gob.ar](https://datos.gob.ar)). Documentación: <https://datosgobar.github.io/series-tiempo-ar-api/>.
- **Datasets:** 357.1 (exportaciones por provincia y país de destino) y 350.1 (exportaciones por provincia y rubro).
- **Unidad:** millones de dólares FOB.

## Hallazgo en los datos

**Chaco reorientó sus exportaciones de Brasil hacia China.** En 1993, China representaba apenas el 0,2 % de lo exportado por la provincia, mientras que Brasil concentraba el 18,3 %. Desde 2001, China es el principal destino individual de Chaco todos los años, con la única excepción de 2012, en que Brasil recuperó el primer puesto. La participación china alcanzó su máximo en 2008 (35,8 %) y en 2024 se ubicó en 27,6 %, con USD 110,9 millones y un crecimiento del 46,4 % respecto de 2023. En el mismo año, Brasil explicó solo el 4,5 % del total. El cambio coincide con el peso de los productos primarios, que en 2024 representaron el 81,3 % de las exportaciones chaqueñas.

### Limitación de los datos

La API devolvió sin valores, para los 32 años, 8 de las 11 series de destino de Misiones y su total provincial. Por ese motivo el dataset tiene **1.152 filas** en lugar de las 1.408 teóricas (256 observaciones omitidas), y las filas de Misiones no tienen `participacion_pct`. El pipeline lo registra como advertencia en el log de ejecución.
