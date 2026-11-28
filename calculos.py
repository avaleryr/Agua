def calcular_caudales(poblacion_actual, tasa_crecimiento_pct, periodo_diseno_anios, dotacion_l_hab_dia, k1=1.2, k2=2.5):
    """
    Calcula la población futura y los caudales de diseño para una PTAP o PTAR.
    - r: tasa de crecimiento anual (%)
    - n: período de diseño en años
    - Dotación: Litros por habitante por día
    - K1: Coeficiente de variación máxima diaria
    - K2: Coeficiente de variación máxima horaria
    """
    r = tasa_crecimiento_pct / 100.0
    
    # 1. Proyección de población futura (Método Geométrico)
    poblacion_futura = poblacion_actual * ((1 + r) ** periodo_diseno_anios)
    
    # 2. Caudal Medio Diario (Qmd) en Litros por segundo (L/s)
    caudal_medio = (poblacion_futura * dotacion_l_hab_dia) / 86400.0
    
    # 3. Caudal Máximo Diario (QMD)
    caudal_max_diario = caudal_medio * k1
    
    # 4. Caudal Máximo Horario (QMH)
    caudal_max_horario = caudal_medio * k2
    
    return {
        "poblacion_futura": round(poblacion_futura, 0),
        "caudal_medio_lps": round(caudal_medio, 4),
        "caudal_max_diario_lps": round(caudal_max_diario, 4),
        "caudal_max_horario_lps": round(caudal_max_horario, 4)
    }

def dimensionar_desarenador(caudal_diseno_lps, trh_minutos=30, tcs_m3_m2_dia=25):
    """
    Dimensionamiento básico de un desarenador rectangular.
    """
    q_m3_dia = caudal_diseno_lps * 86400.0 / 1000.0
    q_m3_h = caudal_diseno_lps * 3.6
    
    trh_horas = trh_minutos / 60.0
    volumen_m3 = q_m3_h * trh_horas
    
    area_m2 = q_m3_dia / tcs_m3_m2_dia
    profundidad_m = volumen_m3 / area_m2 if area_m2 > 0 else 0
    
    return {
        "volumen_m3": round(volumen_m3, 2),
        "area_superficial_m2": round(area_m2, 2),
        "profundidad_util_m": round(profundidad_m, 2)
    }

def calcular_dosificacion_reactivo(caudal_lps, dosis_mg_l, pureza_pct=100.0, densidad_kg_l=1.0):
    """
    Calcula el consumo diario de reactivo químico (neto y comercial).
    """
    caudal_m3_dia = caudal_lps * 86.4
    masa_neta_kg_dia = (caudal_m3_dia * dosis_mg_l) / 1000.0
    
    factor_pureza = pureza_pct / 100.0 if pureza_pct > 0 else 1.0
    masa_comercial_kg_dia = masa_neta_kg_dia / factor_pureza
    
    volumen_comercial_l_dia = masa_comercial_kg_dia / densidad_kg_l if densidad_kg_l > 0 else 0
    
    return {
        "masa_neta_kg_dia": round(masa_neta_kg_dia, 3),
        "masa_comercial_kg_dia": round(masa_comercial_kg_dia, 3),
        "volumen_comercial_l_dia": round(volumen_comercial_l_dia, 3)
    }

def dimensionar_mezcla_rapida(caudal_diseno_lps, tiempo_retencion_seg=3.0, gradiente_s1=800.0, temp_c=20.0):
    """
    Dimensionamiento de cámara de mezcla rápida hidráulica/mecánica.
    """
    q_m3_s = caudal_diseno_lps / 1000.0
    volumen_m3 = q_m3_s * tiempo_retencion_seg
    
    mu = 0.001002 if temp_c >= 18 else 0.001139
    potencia_watts = mu * volumen_m3 * (gradiente_s1 ** 2)
    
    return {
        "volumen_m3": round(volumen_m3, 3),
        "potencia_disipada_w": round(potencia_watts, 1),
        "gradiente_s1": gradiente_s1,
        "tiempo_retencion_seg": tiempo_retencion_seg
    }

def dimensionar_floculacion(caudal_diseno_lps, tiempo_retencion_min=25.0, gradiente_medio_s1=45.0, profundidad_m=3.0):
    """
    Dimensionamiento de unidad de floculación.
    """
    q_m3_min = (caudal_diseno_lps / 1000.0) * 60.0
    volumen_m3 = q_m3_min * tiempo_retencion_min
    area_superficial_m2 = volumen_m3 / profundidad_m if profundidad_m > 0 else 0
    
    mu = 0.001002
    potencia_watts = mu * volumen_m3 * (gradiente_medio_s1 ** 2)
    
    return {
        "volumen_m3": round(volumen_m3, 2),
        "area_superficial_m2": round(area_superficial_m2, 2),
        "profundidad_m": profundidad_m,
        "potencia_disipada_w": round(potencia_watts, 1)
    }

def dimensionar_sedimentacion(caudal_diseno_lps, tasa_carga_m3_m2_dia=30.0, tiempo_retencion_horas=2.5, num_unidades=2):
    """
    Dimensionamiento de sedimentadores convencionales o de alta tasa.
    """
    q_m3_dia = caudal_diseno_lps * 86.4
    q_m3_h = caudal_diseno_lps * 3.6
    
    area_total_m2 = q_m3_dia / tasa_carga_m3_m2_dia
    volumen_total_m3 = q_m3_h * tiempo_retencion_horas
    profundidad_m = volumen_total_m3 / area_total_m2 if area_total_m2 > 0 else 0
    
    area_unidad_m2 = area_total_m2 / num_unidades
    ancho_m = (area_unidad_m2 / 3.0) ** 0.5
    largo_m = ancho_m * 3.0
    
    return {
        "num_unidades": num_unidades,
        "area_total_m2": round(area_total_m2, 2),
        "volumen_total_m3": round(volumen_total_m3, 2),
        "profundidad_util_m": round(profundidad_m, 2),
        "ancho_unidad_m": round(ancho_m, 2),
        "largo_unidad_m": round(largo_m, 2)
    }

def dimensionar_filtracion(caudal_diseno_lps, tasa_filtracion_m3_m2_dia=180.0, num_filtros=4):
    """
    Dimensionamiento de batería de filtros rápidos de arena/antracita.
    """
    q_m3_dia = caudal_diseno_lps * 86.4
    area_total_m2 = q_m3_dia / tasa_filtracion_m3_m2_dia
    area_por_filtro_m2 = area_total_m2 / num_filtros
    
    tasa_lavado = q_m3_dia / (area_por_filtro_m2 * (num_filtros - 1)) if num_filtros > 1 else tasa_filtracion_m3_m2_dia
    
    return {
        "num_filtros": num_filtros,
        "area_total_m2": round(area_total_m2, 2),
        "area_por_filtro_m2": round(area_por_filtro_m2, 2),
        "tasa_en_lavado_m3_m2_dia": round(tasa_lavado, 1)
    }