-- 1. Poblar el catálogo maestro con los procesos unitarios principales
INSERT INTO catalogo_procesos (nombre_proceso, categoria, descripcion) VALUES
('Rejillas y Cribado', 'Pretratamiento', 'Retención de sólidos gruesos y material flotante mediante rejas de barras.'),
('Desarenador', 'Pretratamiento', 'Remoción de partículas discretas pesadas (arenas y gravas) por sedimentación.'),
('Aireación', 'Tratamiento Primario / Químico', 'Transferencia de oxígeno y remoción de gases disueltos o compuestos volátiles.'),
('Mezcla Rápida (Coagulación)', 'Tratamiento Químico', 'Dispersión instantánea de coagulantes para desestabilizar coloides.'),
('Floculación', 'Tratamiento Químico', 'Agitación lenta para promover la aglomeración de partículas (flóculos).'),
('Sedimentación / Decantación', 'Tratamiento Primario', 'Separación de sólidos suspendidos y flóculos por gravedad.'),
('Filtración Rápida / Lenta', 'Tratamiento Terciario / Pulimento', 'Paso del agua a través de medios porosos (arena, antracita) para retener turbidez remanente.'),
('Reactor Biológico (Lodos Activados / UASB)', 'Tratamiento Secundario', 'Degradación biológica de materia orgánica disuelta y coloidal (PTAR).'),
('Desinfección', 'Desinfección', 'Inactivación de microorganismos patógenos mediante cloro, ozono o radiación UV.');

-- 2. Catálogo maestro de reactivos químicos
CREATE TABLE IF NOT EXISTS catalogo_reactivos (
    id SERIAL PRIMARY KEY,
    nombre_reactivo VARCHAR(100) NOT NULL,
    formula_quimica VARCHAR(50),
    funcion VARCHAR(50), -- Ej: Coagulante, Floculante, Desinfectante, Regulador pH
    concentracion_comercial_pct DECIMAL(5, 2) DEFAULT 100.00, -- Pureza comercial (%)
    densidad_kg_l DECIMAL(6, 3) DEFAULT 1.000
);

-- Poblar reactivos comunes
INSERT INTO catalogo_reactivos (nombre_reactivo, formula_quimica, funcion, concentracion_comercial_pct, densidad_kg_l) VALUES
('Sulfato de Aluminio (Alumbre)', 'Al2(SO4)3', 'Coagulante', 50.00, 1.320),
('Policloruro de Aluminio (PAC)', 'Aln(OH)mCl(3n-m)', 'Coagulante', 18.00, 1.200),
('Cloruro Férrico', 'FeCl3', 'Coagulante', 40.00, 1.420),
('Polímero Aniónico / Catiónico', 'Poliacrilamida', 'Floculante', 100.00, 0.800),
('Hipoclorito de Sodio', 'NaClO', 'Desinfectante', 12.50, 1.200),
('Hipoclorito de Calcio', 'Ca(ClO)2', 'Desinfectante', 65.00, 1.000),
('Cal Hidratada', 'Ca(OH)2', 'Regulador pH', 90.00, 0.650);

-- 3. Tabla para asociar reactivos y dosis a una planta específica
CREATE TABLE IF NOT EXISTS dosificacion_planta (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    planta_id UUID REFERENCES plantas(id) ON DELETE CASCADE,
    proceso_tren_id UUID REFERENCES tren_tratamiento_planta(id) ON DELETE CASCADE,
    reactivo_id INT REFERENCES catalogo_reactivos(id),
    dosis_mg_l DECIMAL(10, 4) NOT NULL, -- Dosis óptima obtenida (mg/L o ppm)
    consumo_kg_dia DECIMAL(12, 4), -- Calculado en función del caudal
    created_at TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now()) NOT NULL
);

-- 4. Tabla para guardar los parámetros y resultados de diseño de cada unidad del tren
CREATE TABLE IF NOT EXISTS dimensionamiento_unidades (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    proceso_tren_id UUID REFERENCES tren_tratamiento_planta(id) ON DELETE CASCADE,
    criterios_entrada JSONB NOT NULL, -- Ej: {"tiempo_retencion_min": 30, "carga_superficial": 25}
    resultados_calculo JSONB NOT NULL, -- Ej: {"volumen_m3": 120.5, "area_m2": 40.2, "largo_m": 10, "ancho_m": 4}
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now()) NOT NULL
);