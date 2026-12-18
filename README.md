# Sistema de Control de Contratos de Becas - DBU

Plataforma de escritorio desarrollada en Python y Streamlit para la gestión, validación, autoasignación correlativa y sincronización masiva de bases de datos de becarios en formato Excel (`.xlsx`). Opera bajo una arquitectura modular distribuida que separa estrictamente la capa de interfaz (`frontend`) de la capa de lógica de negocio y persistencia (`backend`).

---

## Arquitectura y Estructura del Proyecto

```text
control_de_contratos_becas_dbu/
├── main.py                                    # Punto de entrada, selector global de base y enrutamiento lateral
├── ejecutar_app.py                            # Script lanzador del servidor local Streamlit para empaquetado
├── compilar.py                                # Orquestador de compilación standalone (.exe) con PyInstaller
├── icono.ico                                  # Ícono del ejecutable compilado
├── .gitignore                                 # Reglas de exclusión para control de versiones
├── README.md                                  # Documentación técnica del proyecto
├── MANUAL DE USUARIO SISTEMA DE CONTROL DE CONTRATOS DBU.pdf
├── backend/
│   ├── cruce_archivos/
│   │   └── comparador_ext.py                  # Motor de respaldo, verificación de duplicados y cruce por identificación
│   ├── db_operaciones/
│   │   ├── contador_excel.py                  # Conteo volumétrico de contratos registrados
│   │   ├── crear_archivo_xlsx.py              # Generación física de plantillas Excel
│   │   ├── datos_academicos.py                # Diccionarios estáticos (facultades, carreras, bancos, etiquetas)
│   │   ├── escaner_bases.py                   # Escaneo dinámico de archivos .xlsx activos en /data
│   │   ├── escritura_excel.py                 # Operaciones CRUD atómicas sobre Excel
│   │   ├── filtros_datos.py                   # Motor lógico de multifiltro en cascada y manejo de celdas vacías
│   │   └── lector_excel.py                    # Extracción de hojas y lectura de DataFrames
│   └── validaciones/
│       ├── autoasignar_cont.py                # Generación correlativa de contratos y autoasignación de códigos
│       ├── validacion_ci.py                   # Validación condicional de Cédula (Módulo 10) y Pasaporte
│       └── validacion_correos.py              # Validación y normalización a minúsculas de correos electrónicos
├── frontend/
│   ├── inicio.py                              # Dashboard e indicadores generales
│   ├── multifiltro.py                         # Componente visual reutilizable de multifiltro tipo Excel
│   ├── ver_datos.py                           # Visualización tabular y filtros dinámicos
│   ├── crear_formato.py                       # Interfaz generadora de plantillas dinámicas (51 columnas base)
│   ├── archivo_ext.py                         # Controlador principal de sincronización externa
│   ├── formularios/
│   │   ├── agregar.py                         # Inserción estructurada de expedientes
│   │   ├── editar.py                          # Edición, seguridad por token (.key) y autoasignación masiva
│   │   └── eliminar.py                        # Eliminación de registros con confirmación modal
│   └── modulos_ext/                           # Componentes visuales auxiliares de cruce
│       ├── select_column.py
│       ├── select_ext.py
│       └── upd_archivo.py
└── data/
    ├── __init__.py
    ├── backup/                                # Copias de seguridad automáticas previas a cada cruce
    ├── duplicados/
    │   └── verificar_duplicados_ext.py        # Submódulo de auditoría y exportación de duplicados externos
    ├── modulos_ext/                           # Controladores distribuidos del flujo de sincronización externa
    │   ├── __init__.py
    │   ├── boton_confirmar.py
    │   ├── cruce_datos_ext.py
    │   ├── select_column.py
    │   ├── select_ext.py
    │   └── upd_archivo.py
    └── security/
        └── token_seguridad.key                # Llave física autorizada para desbloqueo de NUM_CONTRATO
```

---

## Módulos y Funcionalidades Principales

### 1. Motor de Bases Dinámicas y Persistencia (`escaner_bases.py`, `lector_excel.py`, `escritura_excel.py`)
* **Selector Global de Base Activa:** Escanea dinámicamente el directorio `data/` omitiendo carpetas de respaldo y propaga la ruta activa (`dir_db_activa`) a todos los módulos mediante `st.session_state`.
* **Escritura Segura por Hoja:** Utiliza `pd.ExcelWriter(..., engine="openpyxl", mode="a", if_sheet_exists="replace")` para actualizar únicamente la hoja intervenida sin alterar las demás pestañas del libro Excel, controlando bloqueos por archivo abierto (`PermissionError`).

### 2. Generador de Plantillas Dinámicas (`frontend/crear_formato.py`, `backend/db_operaciones/crear_archivo_xlsx.py`)
* Genera libros `.xlsx` estandarizados con las **51 columnas oficiales** del sistema (incluyendo `ORIGEN`, `TIPO_IDENTIFICACION`, `IDENTIFICACION`, `CORREO_INSTITUCIONAL`, `CORREO_PERSONAL`, `PROMEDIO` y `VALOR`) o configuraciones personalizadas de hojas y cabeceras.
* Las hojas predeterminadas se obtienen directamente desde `dic_etiquetas_hojas` en `backend/db_operaciones/datos_academicos.py`:
  * `EXCELENCIA`
  * `VULNERABILIDAD`
  * `DISCAPACIDAD`

### 3. Validaciones de Backend (`backend/validaciones/`)
* **Identificación (`validacion_ci.py`):** Función `validar_IDENTIFICACION(ingreso_ci, tipo_identificacion="CÉDULA")`:
  * **`CÉDULA`:** Verifica exactamente 10 dígitos numéricos, código de provincia válido (`01`-`24` o `30`) y dígito verificador mediante el algoritmo Módulo 10.
  * **`PASAPORTE`:** Omite el algoritmo Módulo 10 y valida únicamente que el campo contenga caracteres (no vacío).
* **Correos Electrónicos (`validacion_correos.py`):** Función `validar_correos(correo_institucional, correo_personal)`:
  * Ambos campos son opcionales (pueden permanecer vacíos `""`).
  * Si se ingresa dato, normaliza ambos correos a minúsculas y elimina espacios laterales.
  * **`CORREO_INSTITUCIONAL`:** Exige terminación exacta en `@uce.edu.ec`, prefijo de usuario no vacío y ausencia de espacios internos.
  * **`CORREO_PERSONAL`:** Exige estructura válida con `@` (`usuario@dominio`) y ausencia de espacios internos.

### 4. Operaciones CRUD y Seguridad (`frontend/formularios/`)
* **Agregar (`agregar.py`):**
  * Formulario segmentado en 7 contenedores (`st.expander`).
  * Datos Personales con selectores `ORIGEN` (`NACIONAL`, `EXTRANJERO`), `TIPO_IDENTIFICACION` (`CÉDULA`, `PASAPORTE`), `IDENTIFICACION` con validación condicional y campos opcionales `CORREO_INSTITUCIONAL` y `CORREO_PERSONAL` validados/normalizados en backend.
  * Información Académica con selectores dependientes (`FACULTAD`/`CARRERA`), autoasignación de `COD CARRERA` y campo `PROMEDIO`.
  * Datos Bancarios con autoasignación de `CODIGO_BANCO` y bloqueo condicional de `TIPO_CUENTA`.
  * Requerimientos y Grupos con campo opcional `VALOR`.
  * Confirmación modal (`@st.dialog`) y asignación automática de `NUM_CONTRATO`.
* **Editar (`editar.py`):**
  * Búsqueda por filtros dinámicos y preservación de celdas vacías mediante opción inicial `""` en todos los selectores (incluidos `lista_opciones_origen` y `lista_opciones_identificacion`).
  * Integración de `CORREO_INSTITUCIONAL` y `CORREO_PERSONAL` con validación y normalización en `confirmacion_emg_editar`, campo opcional `VALOR` en Requerimientos y Grupos y campo `PROMEDIO` en Información Académica.
  * **Bloqueo por Token Físico (`.key`):** El campo `NUM_CONTRATO` permanece bloqueado hasta validar el archivo `token_seguridad.key` cargado mediante `st.file_uploader`.
  * **Autoasignación Masiva:** Botones dedicados para asignar contratos vacíos y códigos de carrera/banco faltantes.
* **Eliminar (`eliminar.py`):** Localización de expedientes mediante filtros y borrado protegido por ventana modal de confirmación.

### 5. Autoasignación Correlativa de Contratos (`backend/validaciones/autoasignar_cont.py`)
* **Mapeo Centralizado (`dic_etiquetas_hojas`):**
  * `EXCELENCIA` -> `-BEA-`
  * `VULNERABILIDAD` -> `-VUL-`
  * `DISCAPACIDAD` -> `-DIS-`
* **`obtener_nuevo_contrato`:** Calcula el correlativo disponible por periodo (`AAAA-AAAA`) y hoja destino, priorizando huecos intermedios antes de incrementar el máximo. Aborta la operación si la hoja no está registrada en `dic_etiquetas_hojas`.
* **`autoasignacion_contratos_vacios`:** Escanea filas con `NUM_CONTRATO` vacío, extrae años de `PERIODO` mediante expresiones regulares (`re`), agrupa correlativos ocupados por periodo independiente y asigna contratos con la etiqueta de `dic_etiquetas_hojas`. Omite expedientes sin periodo válido y aborta si la hoja no está mapeada.
* **`autoasignacion_codigos_diccionarios`:** Inyecta automáticamente `COD CARRERA` y `CODIGO_BANCO` faltantes desde `dic_carrera` y `dic_bancos`.

### 6. Sincronización Externa y Cruce de Datos (`backend/cruce_archivos/comparador_ext.py`, `data/modulos_ext/cruce_datos_ext.py`)
* **Respaldo Preventivo (`backup_principal`):** Clona la base activa en `data/backup/` antes de cualquier escritura.
* **Verificación de Duplicados (`fn_verificar_dupicados_ext`):** Analiza archivos `.xlsx`, `.xls` o `.csv` con respaldo de motores (`openpyxl`, `xlrd`, `read_html`) y exporta los duplicados en `data/duplicados/`.
* **Cruce por Identificación (`fn_cruzar_datos_ext`):**
  * Lectura en texto (`dtype=str`) y normalización mediante `_formatear_IDENTIFICACION`: aplica relleno a 10 dígitos y carácter invisible `\u200b` únicamente a valores estrictamente numéricos (`isdigit()`, cédulas), preservando intactos los códigos alfanuméricos de pasaportes.
  * **Filtro Dinámico de Etiquetas (`filtro_etiqueta`):** Consulta `dic_etiquetas_hojas` según la hoja destino seleccionada y descarta por completo cualquier fila externa cuyo `NUM_CONTRATO` no corresponda a la etiqueta autorizada (`-BEA-`, `-VUL-` o `-DIS-`).
  * **Control de Duplicados:** Etiqueta con `-DUPLICADO` tanto el contrato entrante como el preexistente ante colisiones de `NUM_CONTRATO`, y evita duplicación de `NUM_CUENTA`.
  * **Inyección Segura:** Actualiza únicamente celdas vacías en registros coincidentes por `IDENTIFICACION` e inserta como nuevas filas los registros no encontrados.

---

## Registro de Cambios Recientes

### Actualización 1: Integración de Hoja `DISCAPACIDAD` y Mapeo Centralizado
1. **`backend/db_operaciones/datos_academicos.py`:** Se incorporó `dic_etiquetas_hojas` (`EXCELENCIA: -BEA-`, `VULNERABILIDAD: -VUL-`, `DISCAPACIDAD: -DIS-`).
2. **`frontend/crear_formato.py`:** Se vinculó `lista_hojas_pred` dinámicamente a `list(dic_etiquetas_hojas.keys())`.
3. **`backend/validaciones/autoasignar_cont.py`:** Se reemplazó el condicional binario en `obtener_nuevo_contrato` y `autoasignacion_contratos_vacios` por consulta a `dic_etiquetas_hojas` con control de error ante hojas no mapeadas.
4. **`backend/cruce_archivos/comparador_ext.py`:** Se implementó el filtro dinámico `filtro_etiqueta` consultando `dic_etiquetas_hojas`.

### Actualización 2: Estandarización de Plantilla (50 Columnas) y Soporte de Pasaportes
1. **`frontend/crear_formato.py`:** Se agregaron `ORIGEN`, `TIPO_IDENTIFICACION` y `VALOR`; se renombró `CEDULA` a `IDENTIFICACION` y `GENERAL` a `PROMEDIO`.
2. **`backend/validaciones/validacion_ci.py`:** Se renombró `validar_cedula` a `validar_IDENTIFICACION(ingreso_ci, tipo_identificacion="CÉDULA")`, omitiendo Módulo 10 para `PASAPORTE` y validando únicamente campo no vacío.
3. **`frontend/formularios/agregar.py`:** Se corrigió la variable `lista_opciones_identificacion`, se integró el paso de `tipo_identificacion` al validador y se añadió el campo opcional `VALOR` en `Requerimientos y Grupos`.
4. **`frontend/formularios/editar.py`:** Se declararon `lista_opciones_origen` y `lista_opciones_identificacion` con opción vacía inicial `""` y se incorporó el campo opcional `VALOR` en `Requerimientos y Grupos`.
5. **`backend/cruce_archivos/comparador_ext.py`:** Se actualizó la columna clave a `IDENTIFICACION` y se restringió `zfill(10)` + `\u200b` en `_formatear_IDENTIFICACION` exclusivamente a valores numéricos (`isdigit()`) para proteger códigos alfanuméricos de pasaportes.

### Actualización 3: Desdoblamiento y Validación de Correos (51 Columnas)
1. **`backend/validaciones/validacion_correos.py`:** Se creó el módulo con `validar_correos(correo_institucional, correo_personal)` para validar dominio `@uce.edu.ec` en `CORREO_INSTITUCIONAL`, formato con `@` en `CORREO_PERSONAL`, opcionalidad de ambos campos y conversión forzada a minúsculas.
2. **`frontend/crear_formato.py`:** Se reemplazó `CORREO` por `CORREO_INSTITUCIONAL` y se incorporó `CORREO_PERSONAL` en `lista_columnas_base` (51 columnas oficiales).
3. **`frontend/formularios/agregar.py`:** Se integraron los campos `CORREO_INSTITUCIONAL` y `CORREO_PERSONAL` en Datos Personales y su validación/normalización en `confirmacion_emg_agregar`.
4. **`frontend/formularios/editar.py`:** Se integraron los campos `CORREO_INSTITUCIONAL` y `CORREO_PERSONAL` en Datos Personales y su validación/normalización en `confirmacion_emg_editar`.

### Actualización 4: Cruce Exclusivo para Registros Existentes y Confirmación Modal
1. **`backend/cruce_archivos/comparador_ext.py`:** Se corrigió el quinto parámetro de `fn_cruzar_datos_ext` a `IDENTIFICACION_ext`, se incorporó el parámetro opcional `cruzar_existentes=False` y se agregó la condición de descarte en la rama `else:` para omitir la inserción de estudiantes nuevos cuando la bandera es `True`.
2. **`data/modulos_ext/cruce_datos_ext.py`:** Se agregó el checkbox `check_cruce_existentes` (`value=False`) previo al botón de ejecución y se implementó la ventana emergente global `dialog_cruce` (`@st.dialog("Confirmación de cruce de datos")`) con resumen de parámetros y botón definitivo `btn_conf_cruce`.

### Actualización 5: Motor de Multifiltro Dinámico Tipo Excel en Cascada
1. **`backend/db_operaciones/filtros_datos.py`:** Se creó el motor lógico de filtrado con `ETIQUETA_VACIOS = "(Vacías)"`, normalización interna (`_normalizar_serie_filtro` con limpieza de `\u200b` y detección de nulos/vacíos), extracción ordenada de valores únicos (`fn_obtener_valores_unicos`) y filtrado booleano secuencial (`fn_aplicar_multifiltro`).
2. **`frontend/multifiltro.py`:** Se creó el componente visual reutilizable `renderizar_multifiltro(frame_datos, clave_vista)` con reglas dinámicas en cascada mediante `st.multiselect`, estado aislado por vista/hoja (`status_reglas_filtro`, `contador_reglas_filtro`), controles de adición (`btn_ag_filtro` / `➕`), eliminación individual (`❌`), limpieza total (`btn_limpiar_filtros` / `🧹`) e indicador de registros filtrados.
3. **`frontend/ver_datos.py`:** Se reemplazó el filtro anterior de columna única por `renderizar_multifiltro` retornando `frame_filtrado`.
4. **`frontend/formularios/editar.py`:** Se integró `renderizar_multifiltro` con estado aislado por hoja, validación ante resultados vacíos o ausencia de `NUM_CONTRATO`, y depuración de `lista_contratos` para excluir celdas vacías y duplicados en `select_contrato_editar`.
5. **`frontend/formularios/eliminar.py`:** Se integró `renderizar_multifiltro` con estado aislado por hoja, validación de resultados vacíos y depuración de `lista_contratos` en `select_contrato_eliminar` preservando la confirmación modal `confirmacion_emg`.

### Actualización 6: Columna Clave Dinámica con Validación de Unicidad en Cruce Externo
1. **`backend/cruce_archivos/comparador_ext.py`:**
   * Se creó la función `fn_validar_columna_unica(df_objetivo, nombre_columna, origen_datos, check_identificador)` para bloquear estrictamente el cruce cuando la columna clave elegida contiene valores repetidos (excluyendo celdas vacías), retornando los valores duplicados detectados.
   * Se actualizó `fn_cruzar_datos_ext` reemplazando la columna fija `IDENTIFICACION` por los parámetros dinámicos `col_clave_prin`, `col_clave_ext` y la bandera opcional `check_identificador=False`.
   * Se integró la subfunción `_normalizar_clave`, aplicando relleno a 10 dígitos y carácter invisible (`\u200b`) únicamente cuando `check_identificador=True` y el valor es numérico; en caso contrario ejecuta comparación de texto limpio en mayúsculas.
   * Se agregó validación defensiva sobre la existencia de `NUM_CONTRATO` para permitir cruces en hojas con esquemas personalizados sin afectar la vigencia del filtro `filtro_etiqueta` (`-BEA-`, `-VUL-`, `-DIS-`) en hojas oficiales.
2. **`data/modulos_ext/cruce_datos_ext.py`:**
   * Se reemplazó el selector fijo `select_ci_ext` por los selectores dinámicos en paralelo `select_clave_prin` y `select_clave_ext`, acompañados del aviso de obligatoriedad de columna con datos únicos.
   * Se incorporó el checkbox `check_identificador` (`value=False`) para activar opcionalmente el formato de identificador numérico.
   * Se actualizó la ventana modal `dialog_cruce` para desplegar en el resumen el par de columnas clave (`Columna clave (Principal ↔ Externa)`), el estado de `check_identificador` y propagar ambos parámetros hacia `fn_cruzar_datos_ext`.
---

## Dependencias, Ejecución y Compilación

### Dependencias Principales
* Python 3.x
* `streamlit`
* `pandas`
* `openpyxl`
* `xlrd`
* `pyinstaller` (únicamente para compilación del ejecutable)

### Ejecución en Desarrollo
```bash
streamlit run main.py
```

### Compilación de Ejecutable (Windows)
El ejecutable `Control_de_Contratos_Becas_DBU.exe` lee en tiempo real el código fuente externo (`main.py`, `frontend/`, `backend/`, `data/`). Solo es necesario recompilar si se instalan nuevas librerías o se modifica `ejecutar_app.py`:
```bash
python compilar.py
```