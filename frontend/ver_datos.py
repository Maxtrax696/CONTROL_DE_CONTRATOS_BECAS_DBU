# frontend/ver_datos.py

# Importación del framework gráfico Streamlit
import streamlit as st

# Importación de funciones de lectura desde el backend
from backend.db_operaciones.lector_excel import leer_base_datos, obtener_hojas

# Importación del componente reutilizable de multifiltro
from frontend.multifiltro import renderizar_multifiltro


def renderizar_tabla():
    """Renderiza la vista general de datos con selector de hoja y multifiltro tipo Excel."""
    # Título principal de la vista
    st.header("Visualización de Datos Generales")

    # Variable que obtiene el nombre de la base de datos activa desde el estado de sesión
    acceso_db_funciones = st.session_state.get("base_activa")

    # Validación de base de datos activa seleccionada
    if not acceso_db_funciones:
        st.warning("Seleccione una base de datos activa en el menú lateral.")
        return

    # Variable que construye la ruta relativa de la base de datos activa
    dir_db_activa = f"data/{acceso_db_funciones}"

    # Variable que almacena la lista de hojas disponibles desde el backend
    nombre_hojas = obtener_hojas(dir_db_activa)

    # Validación de existencia de hojas legibles
    if not nombre_hojas:
        st.warning("No se encontró el archivo base o no contiene hojas legibles.")
        return

    # Variable que captura la hoja seleccionada por el usuario
    select_hoja = st.selectbox("Seleccione la hoja a visualizar:", options=nombre_hojas)

    # Variable que almacena el DataFrame principal leído desde el backend
    frame_principal = leer_base_datos(dir_db_activa, select_hoja)

    # Validación de datos existentes en la hoja
    if frame_principal.empty:
        st.warning(f"No hay datos en la hoja seleccionada ({select_hoja}).")
        return

    # Variable que recibe el DataFrame filtrado mediante el componente multifiltro en cascada
    frame_filtrado = renderizar_multifiltro(frame_principal, clave_vista=f"ver_datos_{select_hoja}")

    # Renderizado de la tabla filtrada en la interfaz gráfica
    st.dataframe(frame_filtrado, use_container_width=True)