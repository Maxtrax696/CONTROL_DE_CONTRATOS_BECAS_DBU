# data/modulos_ext/cruce_datos_ext.py

import streamlit as st
import pandas as pd
from backend.db_operaciones.lector_excel import obtener_hojas
from backend.cruce_archivos.comparador_ext import fn_cruzar_datos_ext
import time

# Ventana emergente de confirmación previa a la ejecución del cruce de datos
@st.dialog("Confirmación de cruce de datos")
def dialog_cruce(dir_db_activa, select_hoja_principal, file_cruce_ext, select_hoja_cruce_ext, select_ci_ext, dic_map_cruce, check_cruce_existentes):
    # Variable de texto que define la etiqueta visible para la hoja externa (soporte CSV/HTML sin hoja)
    hoja_ext_mostrar = select_hoja_cruce_ext if select_hoja_cruce_ext else "Única (CSV / HTML)"

    # Variable de texto que traduce el estado booleano del checkbox para el resumen
    estado_check_txt = (
        "Activado (solo registros existentes, no ingresará nuevos)"
        if check_cruce_existentes
        else "Desactivado (actualiza existentes e ingresa nuevos)"
    )

    st.warning("Revise los parámetros antes de modificar la base de datos principal:")
    st.markdown(f"- **Hoja principal:** `{select_hoja_principal}`")
    st.markdown(f"- **Hoja externa:** `{hoja_ext_mostrar}`")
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
                select_ci_ext,
                dic_map_cruce,
                cruzar_existentes=check_cruce_existentes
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
    st.subheader("Cruce e Inyección de Datos")
    
    aviso_verif_previa = st.warning("⚠️ Asegúrese de haber ejecutado la 'Verificación de duplicados' previamente para garantizar un cruce limpio.")
    
    acceso_db_funciones = st.session_state.get("base_activa")
    if not acceso_db_funciones:
        st.error("Seleccione una base de datos activa en el menú lateral.")
        return
        
    dir_db_activa = f"data/{acceso_db_funciones}"
    hojas_principales = obtener_hojas(dir_db_activa)
    
    if not hojas_principales:
        st.error("No se pudo leer la estructura de la base principal.")
        return
        
    select_hoja_principal = st.selectbox("Seleccione la hoja de la base principal:", options=hojas_principales)
    
    file_cruce_ext = st.file_uploader("Cargue el archivo externo depurado (.xlsx, .xls, .csv):", type=["xlsx", "xls", "csv"], key="upd_cruce")
    
    if file_cruce_ext is not None:
        try:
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
                    select_hoja_cruce_ext = st.selectbox("Seleccione la hoja del archivo externo:", options=lector_ext.sheet_names)
                    df_ext = pd.read_excel(lector_ext, sheet_name=select_hoja_cruce_ext, nrows=0)
                
            # Carga de cabeceras principales
            df_prin = pd.read_excel(dir_db_activa, sheet_name=select_hoja_principal, nrows=0)
            
            st.divider()
            st.write("### Identificador Principal Fijo")
            
            # Regla fija obligatoria
            select_ci_ext = st.selectbox(
                "Seleccione la columna equivalente a IDENTIFICACION en el archivo externo:", 
                options=df_ext.columns.tolist()
            )
            
            st.divider()
            st.write("### Mapeo de Columnas Adicionales a Cruzar")
            
            if "status_reglas_cruce" not in st.session_state:
                st.session_state["status_reglas_cruce"] = [0]
                st.session_state["contador_reglas"] = 0
                
            dic_map_cruce = {}
            regla_a_eliminar = None
            
            for r_id in st.session_state["status_reglas_cruce"]:
                col1, col2, col3 = st.columns([4, 4, 1])
                with col1:
                    base_col = st.selectbox(f"Base Principal (Regla {r_id+1}):", options=df_prin.columns.tolist(), key=f"base_cruce_{r_id}")
                with col2:
                    ext_col = st.selectbox(f"Archivo Externo (Regla {r_id+1}):", options=df_ext.columns.tolist(), key=f"ext_cruce_{r_id}")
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
                if not select_ci_ext:
                    st.warning("Debe seleccionar la columna de IDENTIFICACION fija.")
                else:
                    # Invocación de la ventana emergente con el resumen y la confirmación final
                    dialog_cruce(
                        dir_db_activa,
                        select_hoja_principal,
                        file_cruce_ext,
                        select_hoja_cruce_ext,
                        select_ci_ext,
                        dic_map_cruce,
                        check_cruce_existentes
                    )
                        
        except Exception as e:
            st.error(f"Error al estructurar el cruce: {str(e)}")