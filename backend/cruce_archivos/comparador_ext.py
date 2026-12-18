# backend/cruce_archivos/comparador_ext.py

import os
import shutil
import pandas as pd
from backend.db_operaciones.datos_academicos import dic_etiquetas_hojas

def backup_principal(ruta_base_activa):
    """Genera una copia de seguridad antes de modificar la base de datos."""
    nombre_base = os.path.basename(ruta_base_activa)
    directorio_backup = "data/backup"
    ruta_backup = f"{directorio_backup}/backup_{nombre_base}"
    
    if not os.path.exists(directorio_backup):
        os.makedirs(directorio_backup)
        
    try:
        shutil.copy2(ruta_base_activa, ruta_backup)
        return True, ruta_backup
    except Exception:
        return False, None

def fn_verificar_dupicados_ext(archivo_cargado, col_unica_ext, select_hoja_ext_duplicados=None):
    """Verifica y extrae duplicados basados en una columna única."""
    try:
        # Lectura con mecanismo de respaldo de motores
        if archivo_cargado.name.endswith('.csv'):
            df_ext = pd.read_csv(archivo_cargado)
        else:
            motor = "openpyxl" if archivo_cargado.name.endswith('.xlsx') else "xlrd"
            try:
                df_ext = pd.read_excel(archivo_cargado, sheet_name=select_hoja_ext_duplicados, engine=motor)
            except Exception:
                motor_alt = "xlrd" if motor == "openpyxl" else "openpyxl"
                try:
                    df_ext = pd.read_excel(archivo_cargado, sheet_name=select_hoja_ext_duplicados, engine=motor_alt)
                except Exception:
                    df_ext = pd.read_html(archivo_cargado)[0]
            
        # Algoritmo de filtrado por columna única
        mascara_dup = df_ext.duplicated(subset=[col_unica_ext], keep=False)
        df_duplicados = df_ext[mascara_dup].copy()
        
        if df_duplicados.empty:
            return True, "No se encontraron registros duplicados bajo la columna seleccionada.", ""
            
        directorio = "data/duplicados"
        if not os.path.exists(directorio):
            os.makedirs(directorio)
            
        # Sanitización de nomenclatura
        col_sanitizada = str(col_unica_ext).strip().replace(" ", "_")
        nombre_base = os.path.splitext(archivo_cargado.name)[0]
        ruta_salida = f"{directorio}/duplicados_{col_sanitizada}_{nombre_base}.xlsx"
        
        df_duplicados.to_excel(ruta_salida, index=False)
        
        return True, f"Se extrajeron {len(df_duplicados)} registros duplicados exitosamente.", ruta_salida
        
    except Exception as e:
        return False, f"Error técnico durante el análisis: {str(e)}", ""

# Función principal de cruce externo por IDENTIFICACION con bandera opcional cruzar_existentes (False por defecto)
def fn_validar_columna_unica(df_objetivo, nombre_columna, origen_datos="la base", check_identificador=False):
    """Valida que los valores no vacíos de la columna clave seleccionada sean estrictamente únicos."""
    # Validación de existencia de la columna en el DataFrame
    if nombre_columna not in df_objetivo.columns:
        return False, f"No existe la columna '{nombre_columna}' en {origen_datos}."

    # Subfunción interna para normalizar valores antes de detectar duplicidad
    def _limpiar_valor_unico(val):
        # Retorno vacío ante valores nulos de Pandas
        if pd.isna(val):
            return ""
        # Variable con el texto limpio en mayúsculas sin espacios ni carácter invisible
        texto = str(val).replace("\u200b", "").strip().upper()
        # Descarte de representaciones textuales de celdas vacías
        if texto in ["", "NAN", "NONE", "NAT", "<NA>", "NULL"]:
            return ""
        # Eliminación de sufijo decimal residual de lecturas numéricas de Excel
        if texto.endswith(".0"):
            texto = texto[:-2]
        # Relleno a 10 dígitos si está activo el formato de identificador numérico
        if check_identificador and texto.isdigit():
            return texto.zfill(10)
        return texto

    # Variable que almacena la serie normalizada excluyendo celdas vacías
    serie_normalizada = df_objetivo[nombre_columna].apply(_limpiar_valor_unico)
    serie_valida = serie_normalizada[serie_normalizada != ""]

    # Variable con el conteo de frecuencias de cada valor no vacío
    conteo_valores = serie_valida.value_counts()

    # Variable con la lista de valores que aparecen más de una vez
    valores_duplicados = conteo_valores[conteo_valores > 1].index.tolist()

    # Bloqueo del cruce (Opción A) si se detecta al menos un valor repetido
    if valores_duplicados:
        # Variable de texto con hasta 3 ejemplos de valores duplicados para diagnóstico
        ejemplos_dup = ", ".join(valores_duplicados[:3])
        return (
            False,
            f"La columna '{nombre_columna}' en {origen_datos} contiene {len(valores_duplicados)} "
            f"valor(es) duplicado(s) (ej: {ejemplos_dup}). Seleccione una columna de datos únicos."
        )

    return True, "Columna única validada correctamente."


def fn_cruzar_datos_ext(
    dir_db_activa,
    select_hoja_principal,
    file_cruce_ext,
    select_hoja_cruce_ext,
    col_clave_prin,
    col_clave_ext,
    dic_map_cruce,
    cruzar_existentes=False,
    check_identificador=False
):
    """Ejecuta el cruce de datos validando unicidad en las columnas clave dinámicas."""
    # Subfunción que normaliza la columna clave según el estado de check_identificador
    def _normalizar_clave(val):
        # Retorno vacío ante valores nulos de Pandas
        if pd.isna(val):
            return ""

        # Variable con el valor normalizado a texto en mayúsculas sin carácter invisible
        s_val = str(val).replace("\u200b", "").strip().upper()

        # Descarte de representaciones textuales de valores vacíos o nulos
        if s_val in ["", "NAN", "NONE", "NAT", "<NA>", "NULL"]:
            return ""

        # Eliminación de sufijo decimal residual generado por lecturas numéricas de Excel
        if s_val.endswith(".0"):
            s_val = s_val[:-2]

        # Relleno a 10 dígitos y carácter invisible solo si check_identificador está activo y es numérico
        if check_identificador and s_val.isdigit():
            return f"\u200b{s_val.zfill(10)}"

        # Retorno limpio para códigos generales o pasaportes alfanuméricos
        return s_val

    try:
        # Ejecución del respaldo preventivo antes de modificar la base activa
        status_backup, _ = backup_principal(dir_db_activa)
        if not status_backup:
            return False, "Error al crear el backup de seguridad. Se abortó el cruce."

        # Lectura de la base principal en modo texto
        df_principal = pd.read_excel(dir_db_activa, sheet_name=select_hoja_principal, dtype=str).fillna("")

        # Lectura del archivo externo con respaldo de motores (.csv, .xlsx, .xls, HTML)
        if file_cruce_ext.name.endswith('.csv'):
            df_ext = pd.read_csv(file_cruce_ext, dtype=str).fillna("")
        else:
            motor = "openpyxl" if file_cruce_ext.name.endswith('.xlsx') else "xlrd"
            try:
                df_ext = pd.read_excel(file_cruce_ext, sheet_name=select_hoja_cruce_ext, engine=motor, dtype=str).fillna("")
            except Exception:
                motor_alt = "xlrd" if motor == "openpyxl" else "openpyxl"
                try:
                    df_ext = pd.read_excel(file_cruce_ext, sheet_name=select_hoja_cruce_ext, engine=motor_alt, dtype=str).fillna("")
                except Exception:
                    df_ext = pd.read_html(file_cruce_ext)[0].astype(str).fillna("")

        # Validación de existencia de ambas columnas clave seleccionadas
        if col_clave_prin not in df_principal.columns:
            return False, f"La base principal no contiene la columna '{col_clave_prin}'."
        if col_clave_ext not in df_ext.columns:
            return False, f"El archivo externo no contiene la columna '{col_clave_ext}'."

        # Validación estricta de unicidad en la base principal (Opción A)
        es_unica_prin, msg_unica_prin = fn_validar_columna_unica(
            df_principal,
            col_clave_prin,
            origen_datos=f"la base principal ('{select_hoja_principal}')",
            check_identificador=check_identificador
        )
        if not es_unica_prin:
            return False, msg_unica_prin

        # Validación estricta de unicidad en el archivo externo (Opción A)
        es_unica_ext, msg_unica_ext = fn_validar_columna_unica(
            df_ext,
            col_clave_ext,
            origen_datos="el archivo externo",
            check_identificador=check_identificador
        )
        if not es_unica_ext:
            return False, msg_unica_ext

        # Aplicación de formato identificador directamente sobre las columnas solo si check_identificador es True
        if check_identificador:
            df_principal[col_clave_prin] = df_principal[col_clave_prin].apply(_normalizar_clave)
            df_ext[col_clave_ext] = df_ext[col_clave_ext].apply(_normalizar_clave)

        # Serie auxiliar normalizada de la columna clave principal para comparación exacta sin alterar formato original
        serie_clave_prin_norm = df_principal[col_clave_prin].apply(_normalizar_clave)

        # Variable con el sufijo utilizado ante colisiones de NUM_CONTRATO
        sufijo_duplicados = "-DUPLICADO"

        # Variable que obtiene la columna externa mapeada a NUM_CONTRATO (si aplica)
        col_contrato_ext = dic_map_cruce.get("NUM_CONTRATO")

        # Preprocesamiento de contratos repetidos dentro del archivo externo
        if col_contrato_ext and col_contrato_ext in df_ext.columns:
            df_ext["_temp_contrato"] = df_ext[col_contrato_ext].astype(str).str.strip().str.upper()
            mascara_validos = ~df_ext["_temp_contrato"].isin(["", "NAN", "NONE", "NAT"])

            contratos_repetidos = df_ext[mascara_validos]["_temp_contrato"].value_counts()
            contratos_repetidos = contratos_repetidos[contratos_repetidos > 1].index.tolist()

            mascara_aplicar = df_ext["_temp_contrato"].isin(contratos_repetidos)
            if mascara_aplicar.any():
                df_ext.loc[mascara_aplicar, col_contrato_ext] = df_ext.loc[mascara_aplicar, col_contrato_ext].astype(str) + sufijo_duplicados

            df_ext = df_ext.drop(columns=["_temp_contrato"])

        # Contadores y acumulador de filas nuevas
        conteo_actualizados = 0
        conteo_nuevos = 0
        nuevos_registros = []

        # Conjuntos de control de unicidad para NUM_CONTRATO y NUM_CUENTA (con validación defensiva de columna)
        contratos_existentes = set()
        if "NUM_CONTRATO" in df_principal.columns:
            contratos_existentes = set(df_principal["NUM_CONTRATO"].astype(str).str.strip().str.upper())

        cuentas_existentes = set()
        if "NUM_CUENTA" in df_principal.columns:
            cuentas_existentes = set(df_principal["NUM_CUENTA"].astype(str).str.strip().str.upper())

        # Iteración sobre cada registro del archivo externo
        for idx_ext, row_ext in df_ext.iterrows():
            # Variable con la clave normalizada del registro externo actual
            clave_ext_norm = _normalizar_clave(row_ext[col_clave_ext])

            # Omisión de filas sin dato en la columna clave externa
            if clave_ext_norm in ["", "\u200b"]:
                continue

            # Filtro dinámico por etiqueta de hoja si se mapea NUM_CONTRATO
            if col_contrato_ext and col_contrato_ext in df_ext.columns:
                contrato_evaluar = str(row_ext[col_contrato_ext]).strip().upper()
                if contrato_evaluar not in ["", "NAN", "NONE", "NAT"]:
                    hoja_normalizada = str(select_hoja_principal).strip().upper()
                    filtro_etiqueta = dic_etiquetas_hojas.get(hoja_normalizada)
                    if filtro_etiqueta and filtro_etiqueta not in contrato_evaluar:
                        continue

            # Búsqueda exacta de la clave externa dentro de la columna clave principal normalizada
            mascara = serie_clave_prin_norm == clave_ext_norm
            coincidencias = df_principal[mascara]

            if not coincidencias.empty:
                idx_prin = coincidencias.index[0]
                actualizado = False

                for col_prin, col_ext in dic_map_cruce.items():
                    if col_prin not in df_principal.columns or col_ext not in df_ext.columns:
                        continue

                    valor_actual = df_principal.loc[idx_prin, col_prin]
                    valor_nuevo = row_ext[col_ext]

                    # Inyección exclusiva sobre celdas vacías respetando datos existentes
                    if pd.isna(valor_actual) or str(valor_actual).strip().upper() in ["", "NAN", "NONE", "NAT"]:
                        valor_nuevo_str = str(valor_nuevo).strip().upper()

                        if col_prin == "NUM_CONTRATO" and "NUM_CONTRATO" in df_principal.columns and valor_nuevo_str not in ["", "NAN"]:
                            if valor_nuevo_str in contratos_existentes and not valor_nuevo_str.endswith(sufijo_duplicados):
                                mascara_preexistente = df_principal["NUM_CONTRATO"].astype(str).str.strip().str.upper() == valor_nuevo_str
                                df_principal.loc[mascara_preexistente, "NUM_CONTRATO"] = valor_nuevo_str + sufijo_duplicados
                                valor_nuevo = f"{valor_nuevo_str}{sufijo_duplicados}"
                            else:
                                contratos_existentes.add(valor_nuevo_str)

                        if col_prin == "NUM_CUENTA" and valor_nuevo_str not in ["", "NAN"]:
                            if valor_nuevo_str in cuentas_existentes:
                                continue
                            cuentas_existentes.add(valor_nuevo_str)

                        df_principal.at[idx_prin, col_prin] = valor_nuevo
                        actualizado = True

                if actualizado:
                    conteo_actualizados += 1

            else:
                # Descarte de registros nuevos cuando la bandera cruzar_existentes está activa
                if cruzar_existentes:
                    continue

                # Diccionario temporal para construir la fila del nuevo registro
                nuevo_dic = {}
                for col_prin, col_ext in dic_map_cruce.items():
                    if col_ext in df_ext.columns:
                        valor_nuevo = row_ext[col_ext]
                        valor_nuevo_str = str(valor_nuevo).strip().upper()

                        if col_prin == "NUM_CONTRATO" and "NUM_CONTRATO" in df_principal.columns and valor_nuevo_str not in ["", "NAN"]:
                            if valor_nuevo_str in contratos_existentes and not valor_nuevo_str.endswith(sufijo_duplicados):
                                mascara_preexistente = df_principal["NUM_CONTRATO"].astype(str).str.strip().str.upper() == valor_nuevo_str
                                df_principal.loc[mascara_preexistente, "NUM_CONTRATO"] = valor_nuevo_str + sufijo_duplicados
                                nuevo_dic[col_prin] = f"{valor_nuevo_str}{sufijo_duplicados}"
                                continue
                            contratos_existentes.add(valor_nuevo_str)

                        if col_prin == "NUM_CUENTA" and valor_nuevo_str not in ["", "NAN"]:
                            if valor_nuevo_str in cuentas_existentes:
                                nuevo_dic[col_prin] = ""
                                continue
                            cuentas_existentes.add(valor_nuevo_str)

                        nuevo_dic[col_prin] = valor_nuevo

                # Garantiza la inserción de la columna clave en el registro nuevo si no fue mapeada explícitamente
                if col_clave_prin not in nuevo_dic:
                    nuevo_dic[col_clave_prin] = clave_ext_norm if check_identificador else str(row_ext[col_clave_ext]).strip()

                nuevos_registros.append(nuevo_dic)
                conteo_nuevos += 1

        # Anexado de los nuevos registros al DataFrame principal
        if nuevos_registros:
            df_principal = pd.concat([df_principal, pd.DataFrame(nuevos_registros)], ignore_index=True)

        # Limpieza final de representaciones textuales de nulos en la columna clave principal
        if col_clave_prin in df_principal.columns:
            df_principal[col_clave_prin] = df_principal[col_clave_prin].astype(str).replace({"nan": "", "NAN": "", "None": ""})

        # Guardado atómico preservando el resto de hojas del archivo Excel
        try:
            with pd.ExcelWriter(dir_db_activa, engine="openpyxl", mode="a", if_sheet_exists="replace") as writer:
                df_principal.to_excel(writer, sheet_name=select_hoja_principal, index=False)
        except PermissionError:
            return False, f"El archivo '{dir_db_activa}' está abierto. Ciérrelo para permitir el cruce."

        return True, f"Cruce exitoso: {conteo_actualizados} registros actualizados y {conteo_nuevos} nuevos insertados."

    except Exception as e:
        return False, f"Error técnico durante el cruce: {str(e)}"