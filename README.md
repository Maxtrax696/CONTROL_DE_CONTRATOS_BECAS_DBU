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
│   │   └── comparador_ext.py                  # Motor de respaldo, verificación de duplicados y cruce por cédula
│   ├── db_operaciones/
│   │   ├── contador_excel.py                  # Conteo volumétrico de contratos registrados
│   │   ├── crear_archivo_xlsx.py              # Generación física de plantillas Excel
│   │   ├── datos_academicos.py                # Diccionarios estáticos (facultades, carreras, bancos, etiquetas)
│   │   ├── escaner_bases.py                   # Escaneo dinámico de archivos .xlsx activos en /data
│   │   ├── escritura_excel.py                 # Operaciones CRUD atómicas sobre Excel
│   │   └── lector_excel.py                    # Extracción de hojas y lectura de DataFrames
│   └── validaciones/
│       ├── autoasignar_cont.py                # Generación correlativa de contratos y autoasignación de códigos
│       └── validacion_ci.py                   # Validación algorítmica de cédula ecuatoriana (Módulo 10)
├── frontend/
│   ├── inicio.py                              # Dashboard e indicadores generales
│   ├── ver_datos.py                           # Visualización tabular y filtros dinámicos
│   ├── crear_formato.py                       # Interfaz generadora de plantillas dinámicas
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
* **Escritura Segura por Hoja:** Utiliza `pd.ExcelWriter(..., engine="openpyxl", mode="a", if_sheet_exists="replace")` para actualizar únicamente la hoja intervenida sin alterar ni corromper las demás pestañas del libro Excel, controlando bloqueos de archivo abierto (`PermissionError`).

### 2. Generador de Plantillas Dinámicas (`frontend/crear_formato.py`, `backend/db_operaciones/crear_archivo_xlsx.py`)
* Permite crear libros `.xlsx` estandarizados con las 47 columnas oficiales del sistema o configurar hojas y columnas personalizadas mediante controles dinámicos en `st.session_state`.
* Las hojas predeterminadas se obtienen directamente desde las llaves del diccionario centralizado `dic_etiquetas_hojas` en `backend/db_operaciones/datos_academicos.py`:
  * `EXCELENCIA`
  * `VULNERABILIDAD`
  * `DISCAPACIDAD`

### 3. Operaciones CRUD y Seguridad (`frontend/formularios/`)
* **Agregar (`agregar.py`):** Formulario segmentado en contenedores (`st.expander`), selectores dependientes (Facultad/Carrera, Entidad Bancaria/Tipo de Cuenta, Discapacidad/Tipo), validación de cédula (10 dígitos), armado de `PERIODO`, autoasignación automática de `NUM_CONTRATO` y confirmación modal (`@st.dialog`).
* **Editar (`editar.py`):**
  * Búsqueda por filtros dinámicos y preservación de campos vacíos mediante opción inicial `""` en los selectores.
  * **Bloqueo por Token Físico (`.key`):** El campo `NUM_CONTRATO` permanece bloqueado hasta validar el archivo `token_seguridad.key` cargado mediante `st.file_uploader` en modal.
  * **Autoasignación Masiva de Contratos:** Botón dedicado que procesa registros con `NUM_CONTRATO` vacío.
  * **Autoasignación Masiva de Códigos:** Botón dedicado que completa `COD CARRERA` y `CODIGO_BANCO` vacíos consultando `dic_carrera` y `dic_bancos`.
* **Eliminar (`eliminar.py`):** Localización de expedientes mediante filtros y borrado protegido por ventana modal de confirmación.

### 4. Autoasignación Correlativa de Contratos (`backend/validaciones/autoasignar_cont.py`)
* **Mapeo Centralizado (`dic_etiquetas_hojas`):**
  * `EXCELENCIA` -> `-BEA-`
  * `VULNERABILIDAD` -> `-VUL-`
  * `DISCAPACIDAD` -> `-DIS-`
* **`obtener_nuevo_contrato`:** Calcula el correlativo disponible por periodo (`AAAA-AAAA`) y hoja destino, priorizando huecos intermedios antes de incrementar el correlativo máximo. Aborta la operación si la hoja no existe en `dic_etiquetas_hojas`.
* **`autoasignacion_contratos_vacios`:** Escanea filas con `NUM_CONTRATO` vacío, extrae los años de `PERIODO` mediante expresiones regulares (`re`), agrupa correlativos ocupados por periodo independiente y asigna contratos con la etiqueta correspondiente de `dic_etiquetas_hojas`. Omite expedientes sin periodo válido y aborta si la hoja no está mapeada.
* **`autoasignacion_codigos_diccionarios`:** Inyecta automáticamente códigos académicos y bancarios faltantes.

### 5. Sincronización Externa y Cruce de Datos (`backend/cruce_archivos/comparador_ext.py`)
* **Respaldo Preventivo (`backup_principal`):** Clona la base activa en `data/backup/` antes de cualquier escritura.
* **Verificación de Duplicados (`fn_verificar_dupicados_ext`):** Analiza archivos `.xlsx`, `.xls` o `.csv` con respaldo de motores (`openpyxl`, `xlrd`, `read_html`) y exporta los duplicados detectados en `data/duplicados/`.
* **Cruce por Cédula (`fn_cruzar_datos_ext`):**
  * Lectura en texto (`dtype=str`) y formateo de cédulas a 10 dígitos con prefijo `\u200b` para evitar pérdida de ceros iniciales en Excel.
  * **Filtro Dinámico de Etiquetas (`filtro_etiqueta`):** Consulta `dic_etiquetas_hojas` según la hoja destino seleccionada y aplica bloqueo global de fila, descartando cualquier registro externo cuyo `NUM_CONTRATO` no contenga la etiqueta autorizada (`-BEA-`, `-VUL-` o `-DIS-`).
  * **Control de Duplicados:** Etiqueta con el sufijo `-DUPLICADO` tanto el contrato entrante como el preexistente ante colisiones de `NUM_CONTRATO`, y evita duplicación de `NUM_CUENTA`.
  * **Inyección Segura:** Actualiza únicamente celdas vacías en registros coincidentes por `CEDULA` e inserta como nuevas filas los estudiantes no encontrados.

---

## Registro de Cambios (Última Actualización)

1. **`backend/db_operaciones/datos_academicos.py`:** Se agregó el diccionario estático `dic_etiquetas_hojas` para centralizar el mapeo entre hojas oficiales y etiquetas de contrato (`EXCELENCIA: -BEA-`, `VULNERABILIDAD: -VUL-`, `DISCAPACIDAD: -DIS-`).
2. **`frontend/crear_formato.py`:** Se enlazó `lista_hojas_pred` directamente a `list(dic_etiquetas_hojas.keys())`, incorporando la hoja `DISCAPACIDAD` con las 47 columnas base oficiales.
3. **`backend/validaciones/autoasignar_cont.py`:** Se reemplazó el condicional binario (`if/else`) en `obtener_nuevo_contrato` y `autoasignacion_contratos_vacios` por consulta dinámica a `dic_etiquetas_hojas` con validación estricta ante hojas no registradas.
4. **`backend/cruce_archivos/comparador_ext.py`:** Se sustituyó la validación estática en `fn_cruzar_datos_ext` por evaluación dinámica mediante `dic_etiquetas_hojas` y la variable `filtro_etiqueta`, habilitando el cruce restrictivo para contratos `-DIS-`.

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
1. Verificar la presencia de `compilar.py`, `ejecutar_app.py` e `icono.ico` en la raíz del proyecto.
2. Ejecutar:
```bash
python compilar.py
```
3. Ubicar el binario generado (`Control_de_Contratos_Becas_DBU.exe`) junto a la carpeta `data/` para su operación.