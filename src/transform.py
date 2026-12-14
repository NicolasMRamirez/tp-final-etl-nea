"""
TRANSFORM — De datos crudos a un dataset analítico   *** ACÁ TRABAJÁS VOS ***
=============================================================================

Este es el corazón del TP. El Extract ya te trae los datos y el Load ya
sabe guardarlos: lo que falta es convertir lo crudo en algo analizable.

El recorrido es:

    formato ANCHO (como llega de la API)
        fecha        China   Brasil   ...   __TOTAL__
        1993-01-01    12.3     45.6   ...      120.0

              |  ancho_a_largo()          <- TODO 1
              v

    formato LARGO / "tidy" (una fila por observación)
        anio  provincia  destino  valor_musd  total_provincia_musd
        1993  Chaco      China          12.3                 120.0
        1993  Chaco      Brasil         45.6                 120.0

              |  + columnas derivadas     <- TODO 2, 3, 4, 5, 6
              |  + join con rubros        <- TODO 7, 8
              v

    dataset final de 13 columnas

CÓMO TRABAJAR
-------------
Hay 8 TODOs numerados. Hacelos EN ORDEN: cada uno usa el anterior.
Después de cada TODO corré los tests para ver si vas bien:

    python tests/test_transform.py

Las funciones ya tienen su docstring con el CONTRATO (qué recibe, qué
devuelve). Respetalo: el resto del pipeline cuenta con eso.
"""

import logging

import config

# Nombre reservado que usa extract.py para la serie del total provincial
CLAVE_TOTAL = "__TOTAL__"

# Orden final de las columnas del CSV. Es un contrato: el Load lo respeta
# y la consigna del TP lo exige. NO lo modifiques.
COLUMNAS = [
    "anio",
    "provincia",
    "destino",
    "region_destino",
    "valor_musd",
    "total_provincia_musd",
    "participacion_pct",
    "var_interanual_pct",
    "decada",
    "ranking_destino",
    "es_top3",
    "rubro_principal",
    "pp_participacion_pct",
]


# ======================================================================
# 1) ANCHO -> LARGO
# ======================================================================
def extraer_anio(fecha_texto):
    """Convierte '1993-01-01' en el entero 1993.

    Esta te la dejamos resuelta como ejemplo del estilo que esperamos:
    una función corta, con nombre de verbo y un solo trabajo.
    """
    return int(fecha_texto[:4])


def ancho_a_largo(paquetes_destino):
    """CONTRATO: recibe los paquetes crudos de destino; devuelve una lista
    de dicts con una fila por (año, provincia, destino).

    Cada dict debe tener exactamente estas 5 claves:
        anio                  (int)
        provincia             (str)
        destino               (str)
        valor_musd            (float, redondeado a 2 decimales)
        total_provincia_musd  (float, redondeado a 2 decimales)

    Cada paquete tiene esta forma:
        {
          "provincia": "Chaco",
          "orden_columnas": ["China", "Brasil", ..., "__TOTAL__"],
          "data": [["1993-01-01", 12.3, 45.6, ..., 120.0], ...]
        }

    En cada fila de 'data', el elemento 0 es la fecha y los siguientes
    son los valores, EN EL MISMO ORDEN que 'orden_columnas'.

    Ojo con tres cosas:
      - La columna CLAVE_TOTAL no es un destino: no genera fila propia,
        pero su valor va en 'total_provincia_musd' de todas las filas
        de ese año.
      - Si un valor es None, salteá esa observación (patrón 'continue').
      - Redondeá los valores a 2 decimales con round().
    """
    filas = []
    omitidas = 0

    for paquete in paquetes_destino:
        provincia = paquete["provincia"]
        columnas = paquete["orden_columnas"]
        posicion_total = columnas.index(CLAVE_TOTAL)

        for fila_cruda in paquete["data"]:
            anio = extraer_anio(fila_cruda[0])
            valores = fila_cruda[1:]
            total = valores[posicion_total]
            # El total puede venir nulo: se conserva como None para que
            # calcular_participacion() lo trate sin inventar un cero.
            total_redondeado = round(total, 2) if total is not None else None

            for posicion, destino in enumerate(columnas):
                valor = valores[posicion]
                # El total provincial es un agregado, no un país de destino.
                if destino == CLAVE_TOTAL:
                    continue
                # Un dato no publicado por el INDEC no se imputa: se omite.
                if valor is None:
                    omitidas += 1
                    continue
                filas.append({
                    "anio": anio,
                    "provincia": provincia,
                    "destino": destino,
                    "valor_musd": round(valor, 2),
                    "total_provincia_musd": total_redondeado,
                })

    if omitidas:
        logging.warning("  ancho_a_largo: %s observaciones nulas omitidas", omitidas)
    logging.info("  ancho_a_largo: %s filas", len(filas))
    return filas


# ======================================================================
# 2) COLUMNAS DERIVADAS SIMPLES
# ======================================================================
def clasificar_region(destino):
    """Devuelve la región geoeconómica de un país de destino.

    Ejemplos:  'Brasil' -> 'Mercosur'   |   'China' -> 'Asia'

    El mapeo está en config.REGIONES. Si el país NO está en el
    diccionario, devolvé config.REGION_POR_DEFECTO en lugar de romper.
    """
    return config.REGIONES.get(destino, config.REGION_POR_DEFECTO)


def calcular_decada(anio):
    """Devuelve la década de un año como texto.

    Ejemplos:  1993 -> '1990s'   |   2024 -> '2020s'
    """
    inicio_decada = (anio // 10) * 10
    return f"{inicio_decada}s"


def calcular_participacion(valor, total):
    """Qué porcentaje del total exportado representa este destino.

    Ejemplo:  valor=110.93, total=401.74  ->  27.61

    Devolvé None si el total es cero o None: dividir por cero rompe el
    programa, y un dato ausente es más honesto que un cero inventado.
    Redondeá a 2 decimales.
    """
    if valor is None or not total:
        return None
    return round(valor / total * 100, 2)


def agregar_derivadas_simples(filas):
    """Agrega region_destino, decada y participacion_pct a cada fila.

    CONTRATO: modifica y devuelve la misma lista de filas.
    """
    for fila in filas:
        fila["region_destino"] = clasificar_region(fila["destino"])
        fila["decada"] = calcular_decada(fila["anio"])
        fila["participacion_pct"] = calcular_participacion(
            fila["valor_musd"], fila["total_provincia_musd"]
        )
    return filas


# ======================================================================
# 3) VARIACIÓN INTERANUAL
# ======================================================================
def calcular_variacion(actual, anterior):
    """Variación porcentual entre dos valores.

    Fórmula:  (actual - anterior) / anterior * 100
    Ejemplo:  actual=110.93, anterior=75.79  ->  46.36

    Devolvé None si 'anterior' es None o cero. Redondeá a 2 decimales.
    """
    # Sin base de comparación (serie que empieza o base nula) la variación
    # no está definida: se devuelve None en lugar de un valor engañoso.
    if actual is None or not anterior:
        return None
    return round((actual - anterior) / anterior * 100, 2)


def agregar_variacion_interanual(filas):
    """Agrega var_interanual_pct comparando cada fila con el año previo
    del MISMO destino y la MISMA provincia.

    CONTRATO: modifica y devuelve la misma lista de filas. La primera
    observación de cada serie queda con None (no hay año anterior).
    """
    # Índice (provincia, destino, anio) -> valor: permite ubicar el año
    # previo de la MISMA serie en O(1), sin depender del orden de la lista.
    indice = {
        (fila["provincia"], fila["destino"], fila["anio"]): fila["valor_musd"]
        for fila in filas
    }

    for fila in filas:
        clave_anterior = (fila["provincia"], fila["destino"], fila["anio"] - 1)
        valor_anterior = indice.get(clave_anterior)
        fila["var_interanual_pct"] = calcular_variacion(
            fila["valor_musd"], valor_anterior
        )
    return filas


# ======================================================================
# 4) RANKING DE DESTINOS
# ======================================================================
def agregar_ranking(filas, top_n=None):
    """Agrega ranking_destino (1 = el que más exportó) y es_top3 (bool).

    El ranking se calcula DENTRO de cada grupo (provincia, año): ser el
    destino #1 de Chaco en 2024 no dice nada sobre Misiones en 1998.
    Los destinos de config.DESTINOS_SIN_RANKING (agregados como "Resto")
    quedan con ranking_destino=None y es_top3=False.

    CONTRATO: modifica y devuelve la misma lista de filas.
    """
    if top_n is None:
        top_n = config.TOP_N

    grupos = {}
    for fila in filas:
        # "Resto" agrupa a todos los países no desagregados: no es un
        # destino comparable, así que queda fuera del ranking.
        if fila["destino"] in config.DESTINOS_SIN_RANKING:
            fila["ranking_destino"] = None
            fila["es_top3"] = False
            continue
        grupos.setdefault((fila["provincia"], fila["anio"]), []).append(fila)

    for grupo in grupos.values():
        # Orden descendente por valor; ante un empate se desempata por
        # nombre de destino para que el ranking sea determinístico y el
        # CSV quede idéntico entre corridas (idempotencia).
        ordenado = sorted(grupo, key=lambda f: (-f["valor_musd"], f["destino"]))
        for posicion, fila in enumerate(ordenado, start=1):
            fila["ranking_destino"] = posicion
            fila["es_top3"] = posicion <= top_n
    return filas


# ======================================================================
# 5) JOIN CON LOS RUBROS
# ======================================================================
def construir_indice_rubros(paquetes_rubro):
    """CONTRATO: recibe los paquetes crudos de rubro; devuelve un índice

        {(provincia, anio): {"rubro_principal": str,
                             "pp_participacion_pct": float}}

    Ese índice es la "tabla derecha" del join: la clave compuesta
    (provincia, anio) es lo que permite pegarlo al dataset de destinos.

    Para cada (provincia, año):
      - rubro_principal      = el rubro con MAYOR valor ese año.
      - pp_participacion_pct = qué % del total de ese año representan los
                               'Productos primarios', redondeado a 2 dec.

    Los paquetes tienen la misma forma que en ancho_a_largo(), pero sus
    columnas son los 4 rubros (sin columna de total).
    """
    indice = {}

    for paquete in paquetes_rubro:
        provincia = paquete["provincia"]
        rubros = paquete["orden_columnas"]

        for fila_cruda in paquete["data"]:
            anio = extraer_anio(fila_cruda[0])
            # Solo se consideran los rubros con dato publicado ese año.
            valores_por_rubro = {
                rubro: valor
                for rubro, valor in zip(rubros, fila_cruda[1:])
                if valor is not None
            }
            if not valores_por_rubro:
                continue  # sin datos: el LEFT JOIN dejará la fila en None

            total_anual = sum(valores_por_rubro.values())
            indice[(provincia, anio)] = {
                "rubro_principal": max(valores_por_rubro, key=valores_por_rubro.get),
                "pp_participacion_pct": calcular_participacion(
                    valores_por_rubro.get(config.RUBRO_PRIMARIOS), total_anual
                ),
            }

    logging.info("  índice de rubros: %s claves (provincia, año)", len(indice))
    return indice


def unir_con_rubros(filas, indice_rubros):
    """Join por clave compuesta (provincia, anio).

    Debe ser un LEFT JOIN: si una combinación no está en el índice, las
    dos columnas quedan en None, pero LA FILA NO SE PIERDE.

    CONTRATO: modifica y devuelve la misma lista de filas.
    """
    sin_match = {"rubro_principal": None, "pp_participacion_pct": None}
    for fila in filas:
        datos_rubro = indice_rubros.get((fila["provincia"], fila["anio"]), sin_match)
        fila["rubro_principal"] = datos_rubro["rubro_principal"]
        fila["pp_participacion_pct"] = datos_rubro["pp_participacion_pct"]
    return filas


# ======================================================================
# ORQUESTACIÓN DEL TRANSFORM  (ya resuelta: no hace falta tocarla)
# ======================================================================
def ordenar_columnas(filas):
    """Devuelve las filas con las claves en el orden definido por COLUMNAS."""
    return [{columna: fila.get(columna) for columna in COLUMNAS} for fila in filas]


def transformar(datos_crudos):
    """CONTRATO: recibe {'destino': [...], 'rubro': [...]} crudos;
    devuelve la lista de filas finales, ordenadas y con las 13 columnas.

    Fijate cómo esta función 'directora' solo llama a las otras en orden.
    Eso es diseño modular: si mañana cambia una regla, tocás una función.
    """
    logging.info("TRANSFORM: iniciando")

    filas = ancho_a_largo(datos_crudos["destino"])
    filas = agregar_derivadas_simples(filas)
    filas = agregar_variacion_interanual(filas)
    filas = agregar_ranking(filas)

    indice = construir_indice_rubros(datos_crudos["rubro"])
    filas = unir_con_rubros(filas, indice)

    # Las filas sin ranking ("Resto") van al final de cada provincia y año.
    filas.sort(key=lambda f: (f["provincia"], f["anio"],
                              f["ranking_destino"] is None,
                              f["ranking_destino"] or 0))
    filas = ordenar_columnas(filas)

    logging.info("TRANSFORM OK: %s filas x %s columnas", len(filas), len(COLUMNAS))
    return filas
