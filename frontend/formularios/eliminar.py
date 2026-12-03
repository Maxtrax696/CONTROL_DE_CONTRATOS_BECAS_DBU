# frontend/formularios/eliminar.py

import streamlit as st
from backend.db_operaciones.lector_excel import leer_base_datos, obtener_hojas
from backend.db_operaciones.escritura_excel import fn_eliminar_registro
import time
from frontend.multifiltro import renderizar_multifiltro

@st.dialog("Confirmación de Eliminación")
def confirmacion_emg(dir_db_activa, select_hoja, select_contrato_eliminar):
    st.warning(f"¿Está completamente seguro de que desea eliminar el registro **{select_contrato_eliminar}**?")
    st.write("Esta acción modificará la base de datos de manera irreversible.")
    boton_confirmar_del = st.button("Sí, Eliminar Registro", type="primary")
    
    if boton_confirmar_del:
        txt_estado_proceso = "ejecución en proceso, espere"
        
        with st.spinner(txt_estado_proceso):
            conf_operacion = fn_eliminar_registro(dir_db_activa, select_hoja, select_contrato_eliminar)
            
            if conf_operacion:
                st.success("Registro eliminado de la base de datos.")
                time.sleep(3)  # Pausa de 3 segundos antes de recargar la página
                st.rerun()
            else:
                st.error("Error al intentar eliminar el registro.")

def renderizar_formulario_el():
    st.header("Eliminar Registro")
    
    # Validación de acceso
    acceso_db_funciones = st.session_state.get("base_activa")
    if not acceso_db_funciones:
        st.warning("Seleccione una base de datos activa en el menú lateral.")
        return
    dir_db_activa = f"data/{acceso_db_funciones}"
    
    nombre_hojas = obtener_hojas(dir_db_activa)
    if not nombre_hojas:
        st.error("Archivo base no encontrado.")
        return
        
    select_hoja = st.selectbox("Seleccione la hoja:", options=nombre_hojas, key="hoja_eliminar")
    # Inyección de ruta en lectura
    frame_principal = leer_base_datos(dir_db_activa, select_hoja)
    
    if frame_principal.empty:
        st.warning("La base de datos está vacía.")
        return

    # Variable que recibe el DataFrame filtrado mediante el componente multifiltro en cascada
    frame_filtrado = renderizar_multifiltro(frame_principal, clave_vista=f"eliminar_{select_hoja}")

    # Renderizado de la tabla filtrada en la interfaz gráfica
    st.dataframe(frame_filtrado, use_container_width=True)

    # Validación de resultados filtrados y existencia de la columna llave NUM_CONTRATO
    if frame_filtrado.empty:
        st.info("No existen registros que coincidan con los filtros aplicados.")
        return

    if "NUM_CONTRATO" not in frame_filtrado.columns:
        st.error("La hoja seleccionada no contiene la columna NUM_CONTRATO.")
        return

    # Variable que extrae contratos válidos y únicos desde el DataFrame filtrado excluyendo vacíos
    lista_contratos = [
        c for c in frame_filtrado["NUM_CONTRATO"].dropna().astype(str).str.strip().unique().tolist()
        if c and c.upper() not in {"NAN", "NONE", "NAT", "<NA>", "NULL"}
    ]

    # Variable del selector desplegable vinculado a la hoja activa para elegir el registro a eliminar
    select_contrato_eliminar = st.selectbox(
        "NUM_CONTRATO a eliminar:",
        options=[""] + lista_contratos,
        key=f"select_eliminar_{select_hoja}"
    )

    # Despliegue del botón y disparo de la ventana modal de confirmación
    if select_contrato_eliminar:
        if st.button("Eliminar Registro"):
            confirmacion_emg(dir_db_activa, select_hoja, select_contrato_eliminar)