# backend/validaciones/validacion_ci.py

def validar_IDENTIFICACION(ingreso_ci, tipo_identificacion="CÉDULA"):
    """
    Valida la identificación según su tipo:
    - CÉDULA: aplica validación estructural de 10 dígitos y algoritmo Módulo 10.
    - PASAPORTE: omite Módulo 10 y valida únicamente que el campo no esté vacío.
    """
    # Variable booleana que almacenará el resultado final de la validación
    validez_ci = False

    # Validación inicial de tipo de dato recibido
    if not isinstance(ingreso_ci, str):
        return validez_ci

    # Variable con la identificación limpia de espacios en los extremos
    identificacion_limpia = ingreso_ci.strip()

    # Variable con el tipo de identificación normalizado en mayúsculas
    tipo_normalizado = str(tipo_identificacion).strip().upper()

    # Flujo para PASAPORTE: solo verifica que contenga caracteres (no vacío)
    if tipo_normalizado == "PASAPORTE":
        if len(identificacion_limpia) > 0:
            validez_ci = True
        return validez_ci

    # Flujo para CÉDULA: exactamente 10 dígitos numéricos y Módulo 10
    if identificacion_limpia.isdigit() and len(identificacion_limpia) == 10:
        # Código de provincia extraído de los dos primeros dígitos
        provincia = int(identificacion_limpia[0:2])

        # Verificación del código de provincia de Ecuador (01 a 24 y 30)
        if 1 <= provincia <= 24 or provincia == 30:
            # Décimo dígito correspondiente al verificador
            digito_verificador = int(identificacion_limpia[9])
            # Acumulador de la suma ponderada
            suma = 0

            # Algoritmo de Módulo 10 para cédulas ecuatorianas
            for i in range(9):
                valor = int(identificacion_limpia[i])
                if i % 2 == 0:
                    valor *= 2
                    if valor > 9:
                        valor -= 9
                suma += valor

            # Cálculo de la decena superior inmediata
            decena_superior = (suma // 10 + 1) * 10 if suma % 10 != 0 else suma

            # Comparación final con el dígito verificador
            if (decena_superior - suma) == digito_verificador:
                validez_ci = True

    return validez_ci