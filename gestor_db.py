def listar_plantas(db):
    """Obtiene todas las plantas guardadas ordenadas por fecha de creación."""
    res = db.table("plantas").select("*").order("created_at", desc=True).execute()
    return res.data

def cargar_proyecto_completo(db, planta_id):
    """Recupera toda la información relacional de una planta específica."""
    # 1. Datos generales
    planta = db.table("plantas").select("*").eq("id", planta_id).single().execute().data
    
    # 2. Parámetros de población
    pob_res = db.table("parametros_poblacion").select("*").eq("planta_id", planta_id).execute().data
    parametros = pob_res[0] if pob_res else None
    
    # 3. Tren de tratamiento ordenado
    tren = db.table("tren_tratamiento_planta").select("*").eq("planta_id", planta_id).order("orden").execute().data
    
    # 4. Dimensionamiento por cada unidad del tren
    dimensiones = {}
    mapa_tren_a_proceso = {}
    for item in tren:
        mapa_tren_a_proceso[item["id"]] = item["proceso_id"]
        dim_res = db.table("dimensionamiento_unidades").select("*").eq("proceso_tren_id", item["id"]).execute().data
        if dim_res:
            dimensiones[item["proceso_id"]] = dim_res[0]
            
    # 5. Dosificación química
    dosificaciones = db.table("dosificacion_planta").select("*").eq("planta_id", planta_id).execute().data
    for d in dosificaciones:
        # Traducir el proceso_tren_id al proceso_id del catálogo para reconstruir la UI
        d["proceso_id"] = mapa_tren_a_proceso.get(d["proceso_tren_id"])
        
    return {
        "planta": planta,
        "parametros": parametros,
        "tren": tren,
        "dimensiones": dimensiones,
        "dosificaciones": dosificaciones
    }

def eliminar_planta(db, planta_id):
    """Elimina la planta y en cascada todos sus registros asociados."""
    db.table("plantas").delete().eq("id", planta_id).execute()

def limpiar_detalles_planta(db, planta_id):
    """Limpia los hijos de una planta antes de reescribir sus nuevos valores al editar."""
    db.table("parametros_poblacion").delete().eq("planta_id", planta_id).execute()
    db.table("dosificacion_planta").delete().eq("planta_id", planta_id).execute()
    db.table("tren_tratamiento_planta").delete().eq("planta_id", planta_id).execute()