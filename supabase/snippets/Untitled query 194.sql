-- 1. Tabla principal: Plantas o Proyectos de Tratamiento
CREATE TABLE IF NOT EXISTS plantas (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    nombre VARCHAR(255) NOT NULL,
    tipo_planta VARCHAR(50) CHECK (tipo_planta IN ('PTAP', 'PTAR')), -- PTAP: Potable, PTAR: Residual
    ubicacion VARCHAR(255),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now()) NOT NULL
);

-- 2. Tabla de Parámetros de Población y Consumo (asociada a una planta)
CREATE TABLE IF NOT EXISTS parametros_poblacion (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    planta_id UUID REFERENCES plantas(id) ON DELETE CASCADE,
    poblacion_actual INT NOT NULL,
    tasa_crecimiento DECIMAL(5, 2) NOT NULL, -- Ej: 2.50 (%)
    periodo_diseno INT NOT NULL, -- Años de proyección (ej. 20 años)
    dotacion INT NOT NULL, -- Litros / habitante / día
    caudal_medio_lps DECIMAL(10, 4), -- Calculado en L/s
    caudal_max_diario_lps DECIMAL(10, 4), -- Caudal Máximo Diario
    caudal_max_horario_lps DECIMAL(10, 4), -- Caudal Máximo Horario
    created_at TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now()) NOT NULL
);

-- 3. Catálogo de Procesos Posibles (Maestro fijo)
CREATE TABLE IF NOT EXISTS catalogo_procesos (
    id SERIAL PRIMARY KEY,
    nombre_proceso VARCHAR(100) NOT NULL,
    categoria VARCHAR(50), -- Ej: Pretratamiento, Primario, Secundario, Desinfección
    descripcion TEXT
);

-- 4. Tren de Tratamiento seleccionado por Planta (Configuración Activa)
CREATE TABLE IF NOT EXISTS tren_tratamiento_planta (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    planta_id UUID REFERENCES plantas(id) ON DELETE CASCADE,
    proceso_id INT REFERENCES catalogo_procesos(id),
    activo BOOLEAN DEFAULT TRUE,
    orden INT NOT NULL, -- Posición en la línea de flujo (1, 2, 3...)
    created_at TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now()) NOT NULL
);