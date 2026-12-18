# backend/db_operaciones/filtros_datos.py

# Importación de la librería Pandas para manipulación de DataFrames
import pandas as pd

# Constante de texto que identifica las celdas vacías o nulas en los selectores de filtro
ETIQUETA_VACIOS = "(Vacías)"

# Conjunto interno de cadenas que se interpretan como celdas vacías
VALORES_NULOS_TEXTO = {"", "NAN", "NONE", "NAT", "<NA>", "NULL"}


def _normalizar_serie_filtro(serie_columna):
    """Normaliza una serie de Pandas a texto limpio y mapea celdas vacías a ETIQUETA_VACIOS."""
    # Variable booleana que marca las celdas originalmente nulas en Pandas
    mascara_nulos = serie_columna.isna()

    # Variable que almacena la serie convertida a texto sin carácter invisible ni espacios laterales
    serie_texto = (
        serie_columna
        .fillna("")
        .astype(str)
        .str.replace("\u200b", "", regex=False)
        .str.strip()
    )

    # Variable booleana que identifica cadenas equivalentes a vacío o nulo
    mascara_vacios = mascara_nulos | serie_texto.str.upper().isin(VALORES_NULOS_TEXTO)

    # Variable que almacena la serie final reemplazando las celdas vacías por la etiqueta oficial
    serie_normalizada = serie_texto.where(~mascara_vacios, ETIQUETA_VACIOS)

    return serie_normalizada


def fn_obtener_valores_unicos(frame_datos, nombre_columna):
    """Extrae y ordena los valores únicos disponibles de una columna, incluyendo vacíos."""
    # Validación de integridad del DataFrame y existencia de la columna
    if frame_datos is None or frame_datos.empty or nombre_columna not in frame_datos.columns:
        return []

    # Variable que almacena la serie normalizada de la columna objetivo
    serie_normalizada = _normalizar_serie_filtro(frame_datos[nombre_columna])

    # Variable que almacena el conjunto de valores únicos detectados
    valores_unicos = set(serie_normalizada.unique().tolist())

    # Variable booleana que verifica si existen celdas vacías en la columna
    contiene_vacios = ETIQUETA_VACIOS in valores_unicos

    # Eliminación temporal de la etiqueta de vacíos para ordenar el resto alfabéticamente
    valores_unicos.discard(ETIQUETA_VACIOS)

    # Variable que almacena los valores con datos ordenados alfabéticamente (insensible a mayúsculas)
    lista_valores_ordenados = sorted(list(valores_unicos), key=lambda x: x.upper())

    # Inserción de la etiqueta de vacíos al inicio de la lista si corresponde
    if contiene_vacios:
        lista_valores_ordenados.insert(0, ETIQUETA_VACIOS)

    return lista_valores_ordenados


def fn_aplicar_multifiltro(frame_datos, dic_filtros_activos):
    """Aplica secuencialmente las reglas de multifiltro sobre el DataFrame y retorna el resultado."""
    # Validación de DataFrame vacío o sin reglas activas
    if frame_datos is None or frame_datos.empty or not dic_filtros_activos:
        return frame_datos.copy() if frame_datos is not None else pd.DataFrame()

    # Variable que almacena la máscara booleana acumulada inicializada en True para todas las filas
    mascara_total = pd.Series(True, index=frame_datos.index)

    # Iteración sobre cada columna y su lista de valores seleccionados
    for nombre_columna, valores_seleccionados in dic_filtros_activos.items():
        # Omite la regla si la columna no existe o si el usuario no ha seleccionado valores
        if nombre_columna not in frame_datos.columns or not valores_seleccionados:
            continue

        # Variable que almacena la serie normalizada para comparación exacta
        serie_normalizada = _normalizar_serie_filtro(frame_datos[nombre_columna])

        # Variable booleana con la coincidencia de la regla actual
        mascara_columna = serie_normalizada.isin(valores_seleccionados)

        # Intersección lógica (AND) con las reglas previas
        mascara_total = mascara_total & mascara_columna

    # Variable que almacena el DataFrame resultante ya filtrado sin alterar el original
    frame_filtrado = frame_datos[mascara_total].copy()

    return frame_filtrado