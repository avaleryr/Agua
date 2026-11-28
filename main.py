from conexion import conectar_supabase
from calculos import calcular_caudales, dimensionar_desarenador

def main():
    db = conectar_supabase()
    print("¡Conectado exitosamente a Supabase Local!")
    
    # 1. Registrar una nueva planta de prueba
    nueva_planta = {
        "nombre": "Planta Potabilizadora El Progreso",
        "tipo_planta": "PTAP",
        "ubicacion": "Sector Norte"
    }
    
    # Insertar en la tabla 'plantas'
    response = db.table("plantas").insert(nueva_planta).execute()
    planta_creada = response.data[0]
    planta_id = planta_creada["id"]
    print(f"\nPlanta creada con ID: {planta_id} ({planta_creada['nombre']})")
    
    # 2. Definir parámetros de entrada del usuario
    poblacion_actual = 15000       # Habitantes
    tasa_crecimiento = 2.5         # 2.5% anual
    periodo_diseno = 20            # 20 años
    dotacion = 250                 # Litros/hab/día
    
    # 3. Ejecutar el motor matemático de caudales
    resultados_poblacion = calcular_caudales(
        poblacion_actual, tasa_crecimiento, periodo_diseno, dotacion
    )
    print("\nResultados de Caudales Calculados:")
    for k, v in resultados_poblacion.items():
        print(f" - {k}: {v}")
        
    # 4. Guardar los parámetros de población y caudales en Supabase
    datos_parametros = {
        "planta_id": planta_id,
        "poblacion_actual": poblacion_actual,
        "tasa_crecimiento": tasa_crecimiento,
        "periodo_diseno": periodo_diseno,
        "dotacion": dotacion,
        "caudal_medio_lps": resultados_poblacion["caudal_medio_lps"],
        "caudal_max_diario_lps": resultados_poblacion["caudal_max_diario_lps"],
        "caudal_max_horario_lps": resultados_poblacion["caudal_max_horario_lps"]
    }
    db.table("parametros_poblacion").insert(datos_parametros).execute()
    print("\nParámetros y caudales guardados en la tabla 'parametros_poblacion'.")
    
    # 5. Probar dimensionamiento de un proceso (Ej: Desarenador usando el Caudal Máx Diario)
    q_diseno = resultados_poblacion["caudal_max_diario_lps"]
    dim_desarenador = dimensionar_desarenador(q_diseno)
    
    print("\nDimensiones calculadas para el Desarenador:")
    for k, v in dim_desarenador.items():
        print(f" - {k}: {v}")

if __name__ == "__main__":
    main()