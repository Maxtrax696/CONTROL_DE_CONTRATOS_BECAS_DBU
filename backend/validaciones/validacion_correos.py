# backend/validaciones/validacion_correos.py

def validar_correos(correo_institucional, correo_personal):
    """
    Valida y normaliza a minúsculas los correos institucional y personal.
    Ambos campos son opcionales; si contienen texto, valida sus reglas de dominio/formato.
    Retorna: (estado_validez, mensaje_error, correo_inst_limpio, correo_pers_limpio)
    """
    # Variable con el correo institucional normalizado a minúsculas y sin espacios laterales
    correo_inst_limpio = str(correo_institucional).strip().lower() if correo_institucional else ""

    # Variable con el correo personal normalizado a minúsculas y sin espacios laterales
    correo_pers_limpio = str(correo_personal).strip().lower() if correo_personal else ""

    # Dominio institucional obligatorio para CORREO_INSTITUCIONAL
    dominio_institucional = "@uce.edu.ec"

    # Validación de CORREO_INSTITUCIONAL únicamente si el usuario ingresó un dato
    if correo_inst_limpio:
        # Verifica ausencia de espacios internos, existencia de prefijo y terminación exacta en @uce.edu.ec
        if " " in correo_inst_limpio or not correo_inst_limpio.endswith(dominio_institucional) or len(correo_inst_limpio) <= len(dominio_institucional):
            return False, "Error: CORREO_INSTITUCIONAL debe finalizar en '@uce.edu.ec'.", correo_inst_limpio, correo_pers_limpio

    # Validación de CORREO_PERSONAL únicamente si el usuario ingresó un dato
    if correo_pers_limpio:
        # Separación por '@' para verificar estructura mínima válida (usuario@dominio) sin espacios
        partes_personal = correo_pers_limpio.split("@")
        if " " in correo_pers_limpio or len(partes_personal) != 2 or not partes_personal[0] or not partes_personal[1]:
            return False, "Error: CORREO_PERSONAL debe contener un formato válido con '@'.", correo_inst_limpio, correo_pers_limpio

    # Retorno exitoso con ambos correos normalizados a minúsculas para persistencia
    return True, "Correos válidos.", correo_inst_limpio, correo_pers_limpio