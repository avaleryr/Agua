-- ==============================================================================
-- 1. CREACIÓN DE TABLAS PRINCIPALES Y CATÁLOGOS
-- ==============================================================================

CREATE TABLE IF NOT EXISTS public.plantas (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    nombre TEXT NOT NULL,
    tipo_planta TEXT NOT NULL CHECK (tipo_planta IN ('PTAP', 'PTAR')),
    ubicacion TEXT,
    created_at TIMESTAMPTZ DEFAULT now()
);

CREATE TABLE IF NOT EXISTS public.parametros_poblacion (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    planta_id UUID NOT NULL REFERENCES public.plantas(id) ON DELETE CASCADE,
    poblacion_actual INTEGER NOT NULL,
    tasa_crecimiento NUMERIC(6, 3) NOT NULL,
    periodo_diseno INTEGER NOT NULL,
    dotacion NUMERIC(8, 2) NOT NULL,
    caudal_medio_lps NUMERIC(12, 4) NOT NULL,
    caudal_max_diario_lps NUMERIC(12, 4) NOT NULL,
    caudal_max_horario_lps NUMERIC(12, 4) NOT NULL,
    created_at TIMESTAMPTZ DEFAULT now()
);

CREATE TABLE IF NOT EXISTS public.catalogo_procesos (
    id SERIAL PRIMARY KEY,
    nombre_proceso TEXT NOT NULL UNIQUE,
    categoria TEXT NOT NULL,
    descripcion TEXT
);

CREATE TABLE IF NOT EXISTS public.tren_tratamiento_planta (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    planta_id UUID NOT NULL REFERENCES public.plantas(id) ON DELETE CASCADE,
    proceso_id INTEGER NOT NULL REFERENCES public.catalogo_procesos(id) ON DELETE RESTRICT,
    activo BOOLEAN DEFAULT TRUE,
    orden INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS public.dimensionamiento_unidades (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    proceso_tren_id UUID NOT NULL REFERENCES public.tren_tratamiento_planta(id) ON DELETE CASCADE,
    criterios_entrada JSONB NOT NULL,
    resultados_calculo JSONB NOT NULL,
    created_at TIMESTAMPTZ DEFAULT now()
);

CREATE TABLE IF NOT EXISTS public.catalogo_reactivos (
    id SERIAL PRIMARY KEY,
    nombre_reactivo TEXT NOT NULL UNIQUE,
    formula_quimica TEXT,
    funcion TEXT NOT NULL,
    concentracion_comercial_pct NUMERIC(5, 2) NOT NULL DEFAULT 100.00,
    densidad_kg_l NUMERIC(6, 3) NOT NULL DEFAULT 1.000
);

CREATE TABLE IF NOT EXISTS public.dosificacion_planta (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    planta_id UUID NOT NULL REFERENCES public.plantas(id) ON DELETE CASCADE,
    proceso_tren_id UUID REFERENCES public.tren_tratamiento_planta(id) ON DELETE CASCADE,
    reactivo_id INTEGER NOT NULL REFERENCES public.catalogo_reactivos(id) ON DELETE RESTRICT,
    dosis_mg_l NUMERIC(10, 3) NOT NULL,
    consumo_kg_dia NUMERIC(12, 3) NOT NULL,
    created_at TIMESTAMPTZ DEFAULT now()
);

-- ==============================================================================
-- 2. DATOS INICIALES: CATÁLOGO DE PROCESOS UNITARIOS
-- ==============================================================================

INSERT INTO public.catalogo_procesos (nombre_proceso, categoria, descripcion) VALUES
    ('Rejillas y Cribado', 'Pretratamiento', 'Retención de sólidos gruesos y flotantes'),
    ('Desarenador', 'Pretratamiento', 'Remoción de arenas y partículas discretas pesadas'),
    ('Mezcla Rápida (Coagulación)', 'Tratamiento Químico', 'Dispersión rápida de coagulantes para desestabilización coloidal'),
    ('Floculación', 'Tratamiento Químico', 'Agitación lenta para formación y crecimiento de flóculos'),
    ('Sedimentación / Decantación', 'Tratamiento Primario', 'Separación gravitacional de sólidos suspendidos y flóculos'),
    ('Filtración Rápida / Lenta', 'Tratamiento Terciario / Pulimento', 'Remoción de turbiedad remanente mediante medio granular'),
    ('Desinfección', 'Desinfección', 'Inactivación de microorganismos patógenos'),
    ('Reactor Biológico (Lodos Activados)', 'Tratamiento Secundario', 'Degradación biológica aerobia de materia orgánica (PTAR)'),
    ('Aireación / Ecualización', 'Pretratamiento / Secundario', 'Homogeneización de caudales y transferencia de oxígeno')
ON CONFLICT (nombre_proceso) DO NOTHING;

-- ==============================================================================
-- 3. DATOS INICIALES: CATÁLOGO DE REACTIVOS QUÍMICOS
-- ==============================================================================

INSERT INTO public.catalogo_reactivos (nombre_reactivo, formula_quimica, funcion, concentracion_comercial_pct, densidad_kg_l) VALUES
    ('Sulfato de Aluminio (Alumbre)', 'Al2(SO4)3·14H2O', 'Coagulante', 50.00, 1.320),
    ('Policloruro de Aluminio (PAC)', 'Aln(OH)mCl(3n-m)', 'Coagulante', 18.00, 1.250),
    ('Cloruro Férrico', 'FeCl3', 'Coagulante', 40.00, 1.420),
    ('Cal Hidratada', 'Ca(OH)2', 'Regulador de pH', 90.00, 0.650),
    ('Carbonato de Sodio (Soda Ash)', 'Na2CO3', 'Regulador de pH', 99.00, 1.050),
    ('Polímero Catiónico / Aniónico', 'Poliacrilamida', 'Ayudante de Floculación', 100.00, 0.800),
    ('Hipoclorito de Sodio', 'NaClO', 'Desinfectante', 12.50, 1.200),
    ('Hipoclorito de Calcio', 'Ca(ClO)2', 'Desinfectante', 65.00, 0.950),
    ('Cloro Gas', 'Cl2', 'Desinfectante', 99.50, 1.460)
ON CONFLICT (nombre_reactivo) DO NOTHING;

-- ==============================================================================
-- 4. RECARGAR CACHÉ DE ESQUEMA DE POSTGREST
-- ==============================================================================

NOTIFY pgrst, 'reload schema';