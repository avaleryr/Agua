import streamlit as st
import pandas as pd
from conexion import conectar_supabase
from gestor_db import listar_plantas, cargar_proyecto_completo, eliminar_planta, limpiar_detalles_planta
from calculos import (
    calcular_caudales, 
    dimensionar_desarenador, 
    calcular_dosificacion_reactivo,
    dimensionar_mezcla_rapida,
    dimensionar_floculacion,
    dimensionar_sedimentacion,
    dimensionar_filtracion
)

st.set_page_config(page_title="Diseño de Plantas de Agua", layout="wide")
db = conectar_supabase()

# --- INICIALIZAR ESTADO DE SESIÓN ---
if "planta_activa_id" not in st.session_state:
    st.session_state.planta_activa_id = None
if "datos_cargados" not in st.session_state:
    st.session_state.datos_cargados = None

# --- BARRA LATERAL: GESTOR DE PROYECTOS ---
with st.sidebar:
    st.header("🗂️ Gestor de Proyectos")
    
    if st.button("➕ Nuevo Proyecto en Blanco", use_container_width=True):
        st.session_state.planta_activa_id = None
        st.session_state.datos_cargados = None
        st.rerun()
        
    st.divider()
    plantas_guardadas = listar_plantas(db)
    
    if plantas_guardadas:
        opciones_plantas = {f"{p['nombre']} ({p['tipo_planta']})": p["id"] for p in plantas_guardadas}
        nombres_lista = ["-- Selecciona un proyecto --"] + list(opciones_plantas.keys())
        
        # Determinar índice actual si ya hay una planta cargada
        indice_actual = 0
        if st.session_state.planta_activa_id:
            for idx, pid in enumerate(opciones_plantas.values(), start=1):
                if pid == st.session_state.planta_activa_id:
                    indice_actual = idx
                    break
                    
        seleccion_p = st.selectbox("Cargar planta guardada:", nombres_lista, index=indice_actual)
        
        if seleccion_p != "-- Selecciona un proyecto --":
            id_elegido = opciones_plantas[seleccion_p]
            # Cargar desde Supabase solo si cambió la selección
            if st.session_state.planta_activa_id != id_elegido:
                st.session_state.planta_activa_id = id_elegido
                st.session_state.datos_cargados = cargar_proyecto_completo(db, id_elegido)
                st.rerun()
                
            st.success(f"Editando proyecto activo")
            
            # Botón de eliminación con doble confirmación
            with st.expander("⚠️ Zona de Peligro"):
                confirmar_borrado = st.checkbox("Confirmo que deseo eliminar esta planta permanentemente")
                if st.button("🗑️ Eliminar Planta", type="primary", disabled=not confirmar_borrado, use_container_width=True):
                    eliminar_planta(db, id_elegido)
                    st.session_state.planta_activa_id = None
                    st.session_state.datos_cargados = None
                    st.toast("Planta eliminada de la base de datos.")
                    st.rerun()
    else:
        st.info("Aún no hay plantas guardadas en Supabase.")

# Extraer valores por defecto (ya sea de la planta cargada o valores iniciales)
dc = st.session_state.datos_cargados
planta_def = dc["planta"] if dc else {}
param_def = dc["parametros"] if (dc and dc["parametros"]) else {}
dim_def = dc["dimensiones"] if dc else {}
dos_def = dc["dosificaciones"] if dc else []

# --- TÍTULO PRINCIPAL ---
modo_texto = f"✏️ Editando: {planta_def['nombre']}" if dc else "🆕 Nuevo Diseño de Planta"
st.title(f"💧 Diseñador de Plantas de Tratamiento ({modo_texto})")

# --- SECCIÓN 1: DATOS DE LA PLANTA ---
st.header("1. Información General de la Planta")
col1, col2, col3 = st.columns(3)
with col1:
    nombre_planta = st.text_input("Nombre del Proyecto / Planta", value=planta_def.get("nombre", "Planta El Progreso"))
with col2:
    tipos = ["PTAP", "PTAR"]
    idx_tipo = tipos.index(planta_def["tipo_planta"]) if planta_def.get("tipo_planta") in tipos else 0
    tipo_planta = st.selectbox("Tipo de Planta", tipos, index=idx_tipo)
with col3:
    ubicacion = st.text_input("Ubicación", value=planta_def.get("ubicacion", "Sector Norte"))

# --- SECCIÓN 2: POBLACIÓN Y CONSUMO ---
st.header("2. Parámetros de Población y Consumo")
c1, c2, c3, c4 = st.columns(4)
with c1:
    pob_actual = st.number_input("Población Actual (hab)", min_value=100, value=int(param_def.get("poblacion_actual", 15000)), step=500)
with c2:
    tasa_crec = st.number_input("Tasa de Crecimiento (%)", min_value=0.0, value=float(param_def.get("tasa_crecimiento", 2.5)), step=0.1)
with c3:
    periodo = st.number_input("Período de Diseño (años)", min_value=5, value=int(param_def.get("periodo_diseno", 20)), step=5)
with c4:
    dotacion = st.number_input("Dotación (L/hab·día)", min_value=50, value=int(param_def.get("dotacion", 250)), step=10)

resultados_q = calcular_caudales(pob_actual, tasa_crec, periodo, dotacion)

m1, m2, m3, m4 = st.columns(4)
m1.metric("Población Futura", f"{int(resultados_q['poblacion_futura']):,} hab")
m2.metric("Caudal Medio (Qmd)", f"{resultados_q['caudal_medio_lps']} L/s")
m3.metric("Caudal Máx. Diario (QMD)", f"{resultados_q['caudal_max_diario_lps']} L/s")
m4.metric("Caudal Máx. Horario (QMH)", f"{resultados_q['caudal_max_horario_lps']} L/s")

# --- SECCIÓN 3: SELECCIÓN Y ORDEN DEL TREN DE TRATAMIENTO ---
st.header("3. Configuración y Secuencia del Tren de Tratamiento")
procesos_data = db.table("catalogo_procesos").select("*").order("id").execute().data
mapa_procesos = {p["nombre_proceso"]: p for p in procesos_data}
#procesos_db = db.table("catalogo_procesos").select("*").order("id").execute().data
#mapa_procesos = {f"{p['nombre_proceso']} ({p['categoria']})": p for p in procesos_db}
mapa_id_a_etiqueta = {p["id"]: f"{p['nombre_proceso']} ({p['categoria']})" for p in procesos_data}
# Consulta limpia de todo el catálogo de procesos


# Reconstruir selección por defecto desde Supabase si existe un proyecto cargado
if dc and dc["tren"]:
    default_tren = [mapa_id_a_etiqueta[t["proceso_id"]] for t in dc["tren"] if t["proceso_id"] in mapa_id_a_etiqueta]
else:
    default_tren = [
        "Rejillas y Cribado (Pretratamiento)",
        "Desarenador (Pretratamiento)",
        "Mezcla Rápida (Coagulación) (Tratamiento Químico)",
        "Floculación (Tratamiento Químico)",
        "Sedimentación / Decantación (Tratamiento Primario)",
        "Filtración Rápida / Lenta (Tratamiento Terciario / Pulimento)",
        "Desinfección (Desinfección)"
    ]

# Filtra automáticamente los valores por defecto para evitar errores si algún nombre difiere
opciones_disponibles = list(mapa_procesos.keys())
default_seguro = [p for p in default_tren if p in opciones_disponibles]

seleccion_tren = st.multiselect(
    "Selecciona los procesos en el orden en que fluirá el agua:",
    options=opciones_disponibles,
    default=default_seguro
)

procesos_seleccionados = []

if seleccion_tren:
    datos_tren = []
    for idx, nombre_p in enumerate(seleccion_tren, start=1):
        proc = mapa_procesos[nombre_p]
        datos_tren.append({
            "Orden": idx,
            "Proceso": proc["nombre_proceso"],
            "Categoría": proc["categoria"],
            "id": proc["id"]
        })
    
    df_tren = pd.DataFrame(datos_tren)
    df_editado = st.data_editor(
        df_tren,
        column_config={
            "id": None,
            "Orden": st.column_config.NumberColumn("Orden", min_value=1, max_value=20, step=1),
            "Proceso": st.column_config.TextColumn("Proceso Unitario", disabled=True),
            "Categoría": st.column_config.TextColumn("Etapa", disabled=True),
        },
        hide_index=True,
        use_container_width=True
    )
    
    df_ordenado = df_editado.sort_values(by="Orden").reset_index(drop=True)
    flujo_visual = "  ➡️  ".join([f"**{i+1}. {row['Proceso']}**" for i, row in df_ordenado.iterrows()])
    st.info(f"**Línea de flujo resultante:**\n\n{flujo_visual}")
    
    for _, row in df_ordenado.iterrows():
        procesos_seleccionados.append({
            "id": int(row["id"]),
            "nombre_proceso": row["Proceso"],
            "categoria": row["Categoría"]
        })

# --- SECCIÓN 4: DIMENSIONAMIENTO HIDRÁULICO POR UNIDAD ---
st.header("4. Dimensionamiento Hidráulico de Unidades")
q_diseno = resultados_q["caudal_max_diario_lps"]
st.caption(f"Caudal de diseño aplicado a las unidades: **QMD = {q_diseno} L/s**")

dimensiones_por_proceso = {}

for proc in procesos_seleccionados:
    nombre_p = proc["nombre_proceso"]
    proc_id = proc["id"]
    crit_guardados = dim_def.get(proc_id, {}).get("criterios_entrada", {})
    
    if nombre_p == "Desarenador":
        with st.expander(f"📐 {nombre_p}", expanded=True):
            d1, d2 = st.columns(2)
            trh = d1.slider("Tiempo de Retención Hidráulica (min)", 10, 60, int(crit_guardados.get("trh_min", 30)), key="des_trh")
            tcs = d2.slider("Tasa de Carga Superficial (m³/m²·día)", 15, 45, int(crit_guardados.get("tcs", 25)), key="des_tcs")
            res = dimensionar_desarenador(q_diseno, trh, tcs)
            st.info(f"**Volumen:** {res['volumen_m3']} m³ | **Área:** {res['area_superficial_m2']} m² | **Profundidad:** {res['profundidad_util_m']} m")
            dimensiones_por_proceso[proc_id] = {"criterios": {"trh_min": trh, "tcs": tcs}, "resultados": res}

    elif nombre_p == "Mezcla Rápida (Coagulación)":
        with st.expander(f"🌀 {nombre_p}", expanded=True):
            m1, m2 = st.columns(2)
            t_seg = m1.slider("Tiempo de retención (seg)", 1.0, 10.0, float(crit_guardados.get("t_seg", 3.0)), 0.5, key="mr_t")
            grad_mr = m2.slider("Gradiente de velocidad G (s⁻¹)", 500, 1500, int(crit_guardados.get("gradiente", 800)), 50, key="mr_g")
            res = dimensionar_mezcla_rapida(q_diseno, t_seg, grad_mr)
            st.info(f"**Volumen cámara:** {res['volumen_m3']} m³ | **Potencia disipada:** {res['potencia_disipada_w']} W")
            dimensiones_por_proceso[proc_id] = {"criterios": {"t_seg": t_seg, "gradiente": grad_mr}, "resultados": res}

    elif nombre_p == "Floculación":
        with st.expander(f"🔄 {nombre_p}", expanded=True):
            f1, f2, f3 = st.columns(3)
            t_floc = f1.slider("Tiempo de retención (min)", 15, 45, int(crit_guardados.get("t_min", 25)), key="floc_t")
            grad_floc = f2.slider("Gradiente medio G (s⁻¹)", 15, 80, int(crit_guardados.get("gradiente", 45)), key="floc_g")
            prof_floc = f3.number_input("Profundidad útil (m)", 1.5, 5.0, float(crit_guardados.get("profundidad", 3.0)), 0.5, key="floc_h")
            res = dimensionar_floculacion(q_diseno, t_floc, grad_floc, prof_floc)
            st.info(f"**Volumen:** {res['volumen_m3']} m³ | **Área superficial:** {res['area_superficial_m2']} m² | **Potencia requerida:** {res['potencia_disipada_w']} W")
            dimensiones_por_proceso[proc_id] = {"criterios": {"t_min": t_floc, "gradiente": grad_floc, "profundidad": prof_floc}, "resultados": res}

    elif nombre_p == "Sedimentación / Decantación":
        with st.expander(f"⬇️ {nombre_p}", expanded=True):
            s1, s2, s3 = st.columns(3)
            cs_sed = s1.number_input("Carga superficial (m³/m²·día)", 15.0, 180.0, float(crit_guardados.get("carga_sup", 30.0)), 5.0, key="sed_cs")
            trh_sed = s2.slider("Tiempo de retención (horas)", 0.5, 4.5, float(crit_guardados.get("trh_h", 2.5)), 0.5, key="sed_t")
            n_sed = s3.number_input("N° de unidades", 1, 6, int(crit_guardados.get("unidades", 2)), key="sed_n")
            res = dimensionar_sedimentacion(q_diseno, cs_sed, trh_sed, n_sed)
            st.info(
                f"**Área total:** {res['area_total_m2']} m² | **Volumen total:** {res['volumen_total_m3']} m³ | "
                f"**Profundidad:** {res['profundidad_util_m']} m | **Dimensiones c/u ({n_sed} unid):** {res['largo_unidad_m']}m x {res['ancho_unidad_m']}m"
            )
            dimensiones_por_proceso[proc_id] = {"criterios": {"carga_sup": cs_sed, "trh_h": trh_sed, "unidades": n_sed}, "resultados": res}

    elif nombre_p == "Filtración Rápida / Lenta":
        with st.expander(f"⏳ {nombre_p}", expanded=True):
            fi1, fi2 = st.columns(2)
            tasa_f = fi1.slider("Tasa de filtración (m³/m²·día)", 80, 300, int(crit_guardados.get("tasa_filtracion", 180)), 10, key="fil_tasa")
            n_fil = fi2.number_input("N° de filtros en batería", 2, 12, int(crit_guardados.get("num_filtros", 4)), key="fil_n")
            res = dimensionar_filtracion(q_diseno, tasa_f, n_fil)
            st.info(
                f"**Área total filtración:** {res['area_total_m2']} m² | **Área por filtro:** {res['area_por_filtro_m2']} m² | "
                f"**Tasa con 1 filtro en lavado:** {res['tasa_en_lavado_m3_m2_dia']} m³/m²·día"
            )
            dimensiones_por_proceso[proc_id] = {"criterios": {"tasa_filtracion": tasa_f, "num_filtros": n_fil}, "resultados": res}

# --- SECCIÓN 5: SELECCIÓN DE REACTIVOS Y DOSIFICACIÓN POR ETAPA ---
st.header("5. Selección de Reactivos y Puntos de Dosificación")

if not procesos_seleccionados:
    st.warning("⚠️ Selecciona al menos un proceso en el Tren de Tratamiento para asignar reactivos.")
else:
    reactivos_db = db.table("catalogo_reactivos").select("*").order("id").execute().data
    opciones_reactivos = {
        f"{r['nombre_reactivo']} ({r['funcion']} - {r['concentracion_comercial_pct']}%)": r 
        for r in reactivos_db
    }
    lista_etiquetas_reactivos = list(opciones_reactivos.keys())
    mapa_rid_a_etiqueta = {
        r["id"]: f"{r['nombre_reactivo']} ({r['funcion']} - {r['concentracion_comercial_pct']}%)" 
        for r in reactivos_db
    }
    
    opciones_etapas = {
        f"{idx}. {p['nombre_proceso']}": p["id"] 
        for idx, p in enumerate(procesos_seleccionados, start=1)
    }
    lista_etiquetas_etapas = list(opciones_etapas.keys())
    mapa_pid_a_etapa = {v: k for k, v in opciones_etapas.items()}

    cant_inicial_dos = len(dos_def) if dc else 2
    num_dosificaciones = st.number_input(
        "Cantidad de puntos de dosificación química en la planta:",
        min_value=0,
        max_value=15,
        value=cant_inicial_dos,
        step=1
    )

    reactivos_calculados = []

    for i in range(int(num_dosificaciones)):
        dos_item = dos_def[i] if (dc and i < len(dos_def)) else None
        
        # Calcular índices por defecto si estamos cargando una planta guardada
        idx_etapa_def = min(2, len(lista_etiquetas_etapas) - 1)
        if dos_item and dos_item.get("proceso_id") in mapa_pid_a_etapa:
            idx_etapa_def = lista_etiquetas_etapas.index(mapa_pid_a_etapa[dos_item["proceso_id"]])
            
        idx_react_def = i % len(lista_etiquetas_reactivos)
        if dos_item and dos_item.get("reactivo_id") in mapa_rid_a_etiqueta:
            idx_react_def = lista_etiquetas_reactivos.index(mapa_rid_a_etiqueta[dos_item["reactivo_id"]])

        with st.container(border=True):
            st.markdown(f"**Punto de Dosificación #{i + 1}**")
            c_r1, c_r2, c_r3, c_r4 = st.columns([2, 2, 1, 1.5])
            
            with c_r1:
                etapa_sel = st.selectbox("Etapa de inyección", options=lista_etiquetas_etapas, index=idx_etapa_def, key=f"etapa_dos_{i}")
            with c_r2:
                reactivo_sel = st.selectbox("Reactivo químico", options=lista_etiquetas_reactivos, index=idx_react_def, key=f"react_dos_{i}")
            
            datos_r = opciones_reactivos[reactivo_sel]
            proceso_id_destino = opciones_etapas[etapa_sel]
            dosis_inicial = float(dos_item["dosis_mg_l"]) if dos_item else (15.0 if datos_r["funcion"] == "Coagulante" else 2.0)
            
            with c_r3:
                dosis = st.number_input("Dosis (mg/L)", min_value=0.1, value=dosis_inicial, step=0.5, key=f"dosis_val_{i}")
            with c_r4:
                base_caudal = st.selectbox("Caudal base", ["Qmd (Medio)", "QMD (Máx. Diario)"], key=f"q_base_{i}")

            q_usar = resultados_q["caudal_medio_lps"] if "Qmd" in base_caudal else resultados_q["caudal_max_diario_lps"]

            res_quimico = calcular_dosificacion_reactivo(
                caudal_lps=q_usar,
                dosis_mg_l=dosis,
                pureza_pct=float(datos_r["concentracion_comercial_pct"]),
                densidad_kg_l=float(datos_r["densidad_kg_l"])
            )

            st.success(
                f"📍 **{etapa_sel}** ➡️ **{datos_r['nombre_reactivo']}** (`{datos_r['formula_quimica']}`) | "
                f"**Consumo Comercial:** {res_quimico['masa_comercial_kg_dia']} kg/día "
                f"({res_quimico['volumen_comercial_l_dia']} L/día) | "
                f"**Activo puro:** {res_quimico['masa_neta_kg_dia']} kg/día"
            )

            reactivos_calculados.append({
                "proceso_id": proceso_id_destino,
                "etapa_nombre": etapa_sel,
                "reactivo_id": datos_r["id"],
                "reactivo_nombre": datos_r["nombre_reactivo"],
                "dosis_mg_l": dosis,
                "consumo_kg_dia": res_quimico["masa_comercial_kg_dia"],
                "volumen_l_dia": res_quimico["volumen_comercial_l_dia"]
            })

    if reactivos_calculados:
        st.subheader("📋 Resumen Consolidado de Consumo Químico Diario")
        df_resumen_q = pd.DataFrame(reactivos_calculados)[
            ["etapa_nombre", "reactivo_nombre", "dosis_mg_l", "consumo_kg_dia", "volumen_l_dia"]
        ]
        df_resumen_q.columns = ["Etapa del Tren", "Reactivo", "Dosis (mg/L)", "Consumo Comercial (kg/día)", "Volumen (L/día)"]
        st.dataframe(df_resumen_q, hide_index=True, use_container_width=True)

# --- BOTÓN DE GUARDADO / ACTUALIZACIÓN EN SUPABASE ---
st.divider()
texto_boton = "🔄 Actualizar Cambios en esta Planta" if st.session_state.planta_activa_id else "💾 Guardar Nuevo Diseño de Planta"

if st.button(texto_boton, type="primary"):
    if st.session_state.planta_activa_id:
        # MODO EDICIÓN: Actualizar cabecera y limpiar detalles anteriores para reescribirlos
        planta_id = st.session_state.planta_activa_id
        db.table("plantas").update({
            "nombre": nombre_planta,
            "tipo_planta": tipo_planta,
            "ubicacion": ubicacion
        }).eq("id", planta_id).execute()
        
        limpiar_detalles_planta(db, planta_id)
    else:
        # MODO CREACIÓN: Insertar nueva planta
        res_planta = db.table("plantas").insert({
            "nombre": nombre_planta,
            "tipo_planta": tipo_planta,
            "ubicacion": ubicacion
        }).execute()
        planta_id = res_planta.data[0]["id"]
    
    # Insertar parámetros de población
    db.table("parametros_poblacion").insert({
        "planta_id": planta_id,
        "poblacion_actual": pob_actual,
        "tasa_crecimiento": tasa_crec,
        "periodo_diseno": periodo,
        "dotacion": dotacion,
        "caudal_medio_lps": resultados_q["caudal_medio_lps"],
        "caudal_max_diario_lps": resultados_q["caudal_max_diario_lps"],
        "caudal_max_horario_lps": resultados_q["caudal_max_horario_lps"]
    }).execute()
    
    # Insertar tren y dimensiones
    mapa_proceso_a_tren_id = {}
    for orden, proc in enumerate(procesos_seleccionados, start=1):
        res_tren = db.table("tren_tratamiento_planta").insert({
            "planta_id": planta_id,
            "proceso_id": proc["id"],
            "activo": True,
            "orden": orden
        }).execute()
        
        tren_id = res_tren.data[0]["id"]
        mapa_proceso_a_tren_id[proc["id"]] = tren_id
        
        if proc["id"] in dimensiones_por_proceso:
            datos_dim = dimensiones_por_proceso[proc["id"]]
            db.table("dimensionamiento_unidades").insert({
                "proceso_tren_id": tren_id,
                "criterios_entrada": datos_dim["criterios"],
                "resultados_calculo": datos_dim["resultados"]
            }).execute()
        
    # Insertar dosificaciones vinculadas
    for item_r in reactivos_calculados:
        tren_id_asociado = mapa_proceso_a_tren_id.get(item_r["proceso_id"])
        db.table("dosificacion_planta").insert({
            "planta_id": planta_id,
            "proceso_tren_id": tren_id_asociado,
            "reactivo_id": item_r["reactivo_id"],
            "dosis_mg_l": item_r["dosis_mg_l"],
            "consumo_kg_dia": item_r["consumo_kg_dia"]
        }).execute()
        
    # Actualizar memoria de sesión con los datos recién guardados
    st.session_state.planta_activa_id = planta_id
    st.session_state.datos_cargados = cargar_proyecto_completo(db, planta_id)
    st.success(f"¡Proyecto '{nombre_planta}' guardado y sincronizado correctamente en Supabase!")
    st.rerun()