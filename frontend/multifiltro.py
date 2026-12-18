# frontend/multifiltro.py

# Importación del framework gráfico Streamlit
import streamlit as st

# Importación de las funciones de filtrado lógico desde el backend
from backend.db_operaciones.filtros_datos import (
    fn_obtener_valores_unicos,
    fn_aplicar_multifiltro
)


def renderizar_multifiltro(frame_datos, clave_vista="general"):
    """Renderiza el componente multifiltro tipo Excel en cascada y retorna el DataFrame filtrado."""
    # Validación inicial para retornar un DataFrame vacío si no existen datos
    if frame_datos is None or frame_datos.empty:
        return frame_datos

    # Variable con la llave única de sesión para la lista de reglas activas en esta vista
    llave_status_reglas = f"status_reglas_filtro_{clave_vista}"

    # Variable con la llave única de sesión para el contador incremental de reglas en esta vista
    llave_contador_reglas = f"contador_reglas_filtro_{clave_vista}"

    # Inicialización de las llaves de estado de sesión si no existen
    if llave_status_reglas not in st.session_state:
        st.session_state[llave_status_reglas] = [0]
    if llave_contador_reglas not in st.session_state:
        st.session_state[llave_contador_reglas] = 0

    # Variable que almacena la lista de columnas disponibles en el DataFrame actual
    lista_columnas = frame_datos.columns.tolist()

    # Variable que almacena el DataFrame resultante filtrado (se actualiza en cascada por cada regla)
    frame_filtrado = frame_datos.copy()

    # Variable para capturar el ID de la regla a eliminar si el usuario presiona ❌
    regla_a_eliminar = None

    # Contenedor expandible que agrupa los controles del multifiltro
    with st.expander("🔍 Multifiltro de Datos", expanded=True):
        # Iteración sobre cada regla activa registrada en la sesión
        for regla_id in st.session_state[llave_status_reglas]:
            # Distribución horizontal: selector de columna, multiselect de valores y botón eliminar
            col_selector, col_valores, col_eliminar = st.columns([3, 6, 1])

            # Llave única para el selector de columna de la regla actual
            llave_col = f"col_filtro_{clave_vista}_{regla_id}"

            # Llave única para el multiselect de valores de la regla actual
            llave_val = f"val_filtro_{clave_vista}_{regla_id}"

            # Limpieza preventiva si la columna guardada en sesión ya no existe (cambio de hoja/base)
            if llave_col in st.session_state and st.session_state[llave_col] not in lista_columnas:
                st.session_state[llave_col] = lista_columnas[0]

            with col_selector:
                # Variable que almacena la columna seleccionada en la regla actual
                col_seleccionada = st.selectbox(
                    f"Columna (Regla {regla_id + 1}):",
                    options=lista_columnas,
                    key=llave_col
                )

            # Variable que almacena los valores únicos disponibles en cascada desde el backend
            valores_disponibles = fn_obtener_valores_unicos(frame_filtrado, col_seleccionada)

            # Depuración de valores seleccionados previamente que ya no existen tras un filtro superior
            if llave_val in st.session_state:
                st.session_state[llave_val] = [
                    v for v in st.session_state[llave_val] if v in valores_disponibles
                ]

            with col_valores:
                # Variable que almacena la lista de valores marcados en el multiselect
                valores_seleccionados = st.multiselect(
                    f"Valores de {col_seleccionada}:",
                    options=valores_disponibles,
                    placeholder="Todos los valores",
                    key=llave_val
                )

            with col_eliminar:
                st.write("")
                st.write("")
                # Botón individual para eliminar la regla actual
                if st.button("❌", key=f"del_filtro_{clave_vista}_{regla_id}", help="Eliminar regla de filtro"):
                    regla_a_eliminar = regla_id

            # Aplicación inmediata en cascada sobre frame_filtrado mediante el backend
            if valores_seleccionados:
                frame_filtrado = fn_aplicar_multifiltro(
                    frame_filtrado,
                    {col_seleccionada: valores_seleccionados}
                )

        # Eliminación reactiva de la regla seleccionada y limpieza de sus llaves en sesión
        if regla_a_eliminar is not None:
            st.session_state[llave_status_reglas].remove(regla_a_eliminar)
            st.session_state.pop(f"col_filtro_{clave_vista}_{regla_a_eliminar}", None)
            st.session_state.pop(f"val_filtro_{clave_vista}_{regla_a_eliminar}", None)
            st.rerun()

        # Distribución de botones de control e indicador numérico de registros
        col_btn_ag, col_btn_limp, col_indicador = st.columns([2, 2, 4])

        with col_btn_ag:
            # Variable del botón para agregar una nueva regla de filtro
            btn_ag_filtro = st.button(
                "➕ Agregar filtro",
                key=f"btn_ag_{clave_vista}",
                use_container_width=True
            )

        with col_btn_limp:
            # Variable del botón para limpiar todas las reglas y restablecer los filtros
            btn_limpiar_filtros = st.button(
                "🧹 Limpiar filtros",
                key=f"btn_limpiar_{clave_vista}",
                use_container_width=True
            )

        with col_indicador:
            # Variable con el total de registros originales de la hoja
            total_registros = len(frame_datos)

            # Variable con el total de registros tras aplicar los filtros
            registros_filtrados = len(frame_filtrado)

            st.write("")
            st.markdown(f"**Mostrando {registros_filtrados} de {total_registros} registros**")

        # Acción para añadir una nueva regla incremental
        if btn_ag_filtro:
            st.session_state[llave_contador_reglas] += 1
            st.session_state[llave_status_reglas].append(st.session_state[llave_contador_reglas])
            st.rerun()

        # Acción para limpiar todas las reglas activas y reiniciar con una regla en blanco
        if btn_limpiar_filtros:
            for r_id in st.session_state[llave_status_reglas]:
                st.session_state.pop(f"col_filtro_{clave_vista}_{r_id}", None)
                st.session_state.pop(f"val_filtro_{clave_vista}_{r_id}", None)
            st.session_state[llave_contador_reglas] += 1
            st.session_state[llave_status_reglas] = [st.session_state[llave_contador_reglas]]
            st.rerun()

    return frame_filtrado