# data/modulos_ext/cruce_datos_ext.py

# Importación de librerías de interfaz, manipulación de cabeceras y temporización
import streamlit as st
import pandas as pd
import time

# Importación de funciones de lectura y cruce desde el backend
from backend.db_operaciones.lector_excel import obtener_hojas
from backend.cruce_archivos.comparador_ext import fn_cruzar_datos_ext


# Ventana emergente de confirmación previa a la ejecución del cruce de datos
@st.dialog("Confirmación de cruce de datos")
def dialog_cruce(
    dir_db_activa,
    select_hoja_principal,
    file_cruce_ext,
    select_hoja_cruce_ext,
    select_clave_prin,
    select_clave_ext,
    dic_map_cruce,
    check_cruce_existentes,
    check_identificador
):
    """Muestra el resumen de parámetros del cruce y dispara la ejecución definitiva en el backend."""
    # Variable de texto que define la etiqueta visible para la hoja externa (soporte CSV/HTML sin hoja)
    hoja_ext_mostrar = select_hoja_cruce_ext if select_hoja_cruce_ext else "Única (CSV / HTML)"

    # Variable de texto que traduce el estado booleano del checkbox de registros existentes
    estado_check_txt = (
        "Activado (solo registros existentes, no ingresará nuevos)"
        if check_cruce_existentes
        else "Desactivado (actualiza existentes e ingresa nuevos)"
    )

    # Variable de texto que traduce el estado booleano del formato identificador
    estado_identificador_txt = (
        "Activado (relleno a 10 dígitos para valores numéricos)"
        if check_identificador
        else "Desactivado (comparación de texto estándar)"
    )

    st.warning("Revise los parámetros antes de modificar la base de datos principal:")
    st.markdown(f"- **Hoja principal:** `{select_hoja_principal}`")
    st.markdown(f"- **Hoja externa:** `{hoja_ext_mostrar}`")
    st.markdown(f"- **Columna clave (Principal ↔ Externa):** `{select_clave_prin}` ↔ `{select_clave_ext}`")
    st.markdown(f"- **Formato identificador (cédulas):** {estado_identificador_txt}")
    st.markdown(f"- **Modo de cruce:** {estado_check_txt}")

    st.write("**Mapeo de columnas seleccionado:**")
    if dic_map_cruce:
        for col_prin, col_ext in dic_map_cruce.items():
            st.markdown(f"- `{col_prin}` ← `{col_ext}`")
    else:
        st.info("Sin columnas adicionales mapeadas.")

    # Botón definitivo que confirma y dispara el proceso de cruce en el backend
    btn_conf_cruce = st.button("Confirmar y Ejecutar Cruce", type="primary")

    if btn_conf_cruce:
        # Variable de texto para el indicador de carga durante el procesamiento
        txt_estado_proceso = "ejecución en proceso, espere"
        with st.spinner(txt_estado_proceso):
            # Variables de retorno del backend con el estado booleano y mensaje del cruce
            status, msg = fn_cruzar_datos_ext(
                dir_db_activa,
                select_hoja_principal,
                file_cruce_ext,
                select_hoja_cruce_ext,
                select_clave_prin,
                select_clave_ext,
                dic_map_cruce,
                cruzar_existentes=check_cruce_existentes,
                check_identificador=check_identificador
            )

            if status:
                st.success(msg)
                time.sleep(4)
                # Limpieza de estados de reglas antes de reiniciar la vista
                st.session_state["status_reglas_cruce"] = [0]
                st.session_state["contador_reglas"] = 0
                st.rerun()
            else:
                st.error(msg)


def renderizar_cruce():
    """Renderiza el formulario de configuración de cruce de datos con selección dinámica de columna clave única."""
    st.subheader("Cruce e Inyección de Datos")

    # Contenedor de advertencia previa sobre depuración de duplicados
    aviso_verif_previa = st.warning(
        "⚠️ Asegúrese de haber ejecutado la 'Verificación de duplicados' previamente para garantizar un cruce limpio."
    )

    # Variable que obtiene el nombre de la base de datos activa desde el estado de sesión
    acceso_db_funciones = st.session_state.get("base_activa")
    if not acceso_db_funciones:
        st.error("Seleccione una base de datos activa en el menú lateral.")
        return

    # Variable con la ruta relativa hacia la base de datos activa
    dir_db_activa = f"data/{acceso_db_funciones}"

    # Variable con la lista de hojas disponibles en la base principal
    hojas_principales = obtener_hojas(dir_db_activa)

    if not hojas_principales:
        st.error("No se pudo leer la estructura de la base principal.")
        return

    # Variable que almacena la hoja principal seleccionada por el usuario
    select_hoja_principal = st.selectbox("Seleccione la hoja de la base principal:", options=hojas_principales)

    # Variable del cargador de archivo externo (.xlsx, .xls, .csv)
    file_cruce_ext = st.file_uploader(
        "Cargue el archivo externo depurado (.xlsx, .xls, .csv):",
        type=["xlsx", "xls", "csv"],
        key="upd_cruce"
    )

    if file_cruce_ext is not None:
        try:
            # Variables iniciales para las cabeceras y hoja del archivo externo
            df_ext = None
            select_hoja_cruce_ext = None

            if file_cruce_ext.name.endswith('.csv'):
                df_ext = pd.read_csv(file_cruce_ext, nrows=0)
            else:
                motor = "openpyxl" if file_cruce_ext.name.endswith('.xlsx') else "xlrd"
                try:
                    lector_ext = pd.ExcelFile(file_cruce_ext, engine=motor)
                except Exception:
                    motor_alt = "xlrd" if motor == "openpyxl" else "openpyxl"
                    try:
                        lector_ext = pd.ExcelFile(file_cruce_ext, engine=motor_alt)
                    except Exception:
                        lector_ext = None
                        df_ext = pd.read_html(file_cruce_ext)[0]

                if lector_ext is not None:
                    select_hoja_cruce_ext = st.selectbox(
                        "Seleccione la hoja del archivo externo:",
                        options=lector_ext.sheet_names
                    )
                    df_ext = pd.read_excel(lector_ext, sheet_name=select_hoja_cruce_ext, nrows=0)

            # Carga exclusiva de cabeceras de la hoja principal seleccionada
            df_prin = pd.read_excel(dir_db_activa, sheet_name=select_hoja_principal, nrows=0)

            st.divider()
            st.write("### Columna Clave de Validación (Datos Únicos)")
            st.info(
                "Seleccione en ambos archivos una columna que contenga **datos únicos** (sin valores repetidos) "
                "para emparejar los registros. El cruce se bloqueará si existen duplicados en la columna elegida."
            )

            # Distribución en dos columnas paralelas para los selectores de columna llave
            col_clave_1, col_clave_2 = st.columns(2)

            with col_clave_1:
                # Variable del selector para la columna única de la base principal
                select_clave_prin = st.selectbox(
                    "Columna única en Base Principal:",
                    options=df_prin.columns.tolist(),
                    key=f"select_clave_prin_{select_hoja_principal}"
                )

            with col_clave_2:
                # Variable del selector para la columna única equivalente en el archivo externo
                select_clave_ext = st.selectbox(
                    "Columna única en Archivo Externo:",
                    options=df_ext.columns.tolist(),
                    key=f"select_clave_ext_{select_hoja_cruce_ext}"
                )

            # Checkbox para activar el formato de identificador numérico (relleno a 10 dígitos y protección de ceros)
            check_identificador = st.checkbox(
                "Tratar columna clave como identificador numérico (relleno a 10 dígitos para cédulas)",
                value=False
            )

            st.divider()
            st.write("### Mapeo de Columnas Adicionales a Cruzar")

            # Inicialización de estado de sesión para reglas dinámicas de cruce
            if "status_reglas_cruce" not in st.session_state:
                st.session_state["status_reglas_cruce"] = [0]
                st.session_state["contador_reglas"] = 0

            # Diccionario que almacena el mapeo final {columna_principal: columna_externa}
            dic_map_cruce = {}
            regla_a_eliminar = None

            for r_id in st.session_state["status_reglas_cruce"]:
                col1, col2, col3 = st.columns([4, 4, 1])
                with col1:
                    base_col = st.selectbox(
                        f"Base Principal (Regla {r_id + 1}):",
                        options=df_prin.columns.tolist(),
                        key=f"base_cruce_{r_id}"
                    )
                with col2:
                    ext_col = st.selectbox(
                        f"Archivo Externo (Regla {r_id + 1}):",
                        options=df_ext.columns.tolist(),
                        key=f"ext_cruce_{r_id}"
                    )
                with col3:
                    st.write("")
                    st.write("")
                    if st.button("❌", key=f"del_cruce_{r_id}", help="Eliminar regla"):
                        regla_a_eliminar = r_id

                dic_map_cruce[base_col] = ext_col

            if regla_a_eliminar is not None:
                st.session_state["status_reglas_cruce"].remove(regla_a_eliminar)
                st.rerun()

            if st.button("➕ Agregar regla de cruce"):
                st.session_state["contador_reglas"] += 1
                st.session_state["status_reglas_cruce"].append(st.session_state["contador_reglas"])
                st.rerun()

            st.divider()

            # Checkbox para restringir el cruce únicamente a registros ya existentes (desactivado por defecto)
            check_cruce_existentes = st.checkbox(
                "Cruzar únicamente los datos para los registros existentes (no ingresará nuevos)",
                value=False
            )

            if st.button("Ejecutar Cruce de Datos", type="primary"):
                if not select_clave_prin or not select_clave_ext:
                    st.warning("Debe seleccionar la columna única en la base principal y en el archivo externo.")
                else:
                    # Invocación de la ventana emergente con el resumen y la confirmación final
                    dialog_cruce(
                        dir_db_activa,
                        select_hoja_principal,
                        file_cruce_ext,
                        select_hoja_cruce_ext,
                        select_clave_prin,
                        select_clave_ext,
                        dic_map_cruce,
                        check_cruce_existentes,
                        check_identificador
                    )

        except Exception as e:
            st.error(f"Error al estructurar el cruce: {str(e)}")