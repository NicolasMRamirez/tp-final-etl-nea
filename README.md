# Pipeline ETL de exportaciones del NEA (1993–2024)

Trabajo Práctico Integrador — Unidad II, Fundamentos de la Programación.
Diplomatura Universitaria en Data Analytics e Inteligencia Artificial Aplicada (UNNE).

> **Estado:** en desarrollo. Las etapas de transformación y carga se completan de forma incremental (ver historial de commits).

## Qué hace este pipeline

El programa construye un dataset analítico sobre las exportaciones de las cuatro provincias del Nordeste Argentino —Chaco, Corrientes, Formosa y Misiones— desglosadas por país de destino, entre 1993 y 2024. El proceso se organiza en tres etapas independientes:

1. **Extract** (`src/extract.py`): consulta la API de Series de Tiempo de datos.gob.ar y guarda las respuestas sin modificar en `data/raw/`.
2. **Transform** (`src/transform.py`): convierte los datos de formato ancho a largo, descarta los valores nulos y el total provincial (que no es un destino), y deriva nuevas variables: región geoeconómica del destino, década, participación porcentual, variación interanual y ranking de destinos por provincia y año. Por último, incorpora mediante un *LEFT JOIN* el rubro principal exportado y el peso de los productos primarios.
3. **Load** (`src/load.py`): ejecuta controles de calidad que detienen el proceso si detectan un problema crítico y genera las salidas finales.

`src/main.py` orquesta las tres etapas, y `config.py` concentra los parámetros (IDs de series, rutas y mapeos), separados de la lógica.

### Salidas

| Archivo | Contenido |
|---|---|
| `data/processed/exportaciones_nea.csv` | Dataset final: 13 columnas, ~1.408 filas (4 provincias × 11 destinos × 32 años) |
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

## Fuente de los datos

- **Organismo productor:** Instituto Nacional de Estadística y Censos (INDEC).
- **Acceso:** [API de Series de Tiempo](https://apis.datos.gob.ar/series/api/) del portal de datos abiertos del Estado argentino ([datos.gob.ar](https://datos.gob.ar)). Documentación: <https://datosgobar.github.io/series-tiempo-ar-api/>.
- **Datasets:** 357.1 (exportaciones por provincia y país de destino) y 350.1 (exportaciones por provincia y rubro).
- **Unidad:** millones de dólares FOB.

## Hallazgo en los datos

_Pendiente: se completará a partir del análisis del CSV final una vez terminado el pipeline._
