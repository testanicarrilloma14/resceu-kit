-- Esquema de la base de datos SQLite de rescEU-Kit.
-- Las restricciones CHECK son una segunda red de seguridad: aunque el código
-- fallase, la base de datos nunca aceptaría stock negativo.

CREATE TABLE IF NOT EXISTS categorias (
    id          INTEGER PRIMARY KEY,
    slug        TEXT    NOT NULL UNIQUE,
    nombre      TEXT    NOT NULL,
    descripcion TEXT    NOT NULL,
    orden       INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS kits (
    id               INTEGER PRIMARY KEY,
    categoria_id     INTEGER NOT NULL REFERENCES categorias(id),
    sku              TEXT    NOT NULL UNIQUE,
    nombre           TEXT    NOT NULL,
    descripcion      TEXT    NOT NULL,
    precio_centimos  INTEGER NOT NULL CHECK (precio_centimos > 0),
    stock            INTEGER NOT NULL CHECK (stock >= 0),
    stock_bloqueado  INTEGER NOT NULL DEFAULT 0
                     CHECK (stock_bloqueado >= 0 AND stock_bloqueado <= stock),
    litros_agua      INTEGER NOT NULL DEFAULT 0,
    raciones         INTEGER NOT NULL DEFAULT 0,
    peso_kg          REAL    NOT NULL,
    vida_util_meses  INTEGER NOT NULL
);

-- Artículos que contiene cada kit (relación 1 kit -> 1..* elementos).
CREATE TABLE IF NOT EXISTS elementos_kit (
    id               INTEGER PRIMARY KEY,
    kit_id           INTEGER NOT NULL REFERENCES kits(id) ON DELETE CASCADE,
    nombre_articulo  TEXT    NOT NULL,
    cantidad         INTEGER NOT NULL CHECK (cantidad > 0),
    es_critico       INTEGER NOT NULL DEFAULT 0 CHECK (es_critico IN (0, 1))
);

-- Los datos personales se guardan cifrados (RNF-04, RGPD).
CREATE TABLE IF NOT EXISTS pedidos (
    id                 INTEGER PRIMARY KEY,
    codigo             TEXT    NOT NULL UNIQUE,
    creado_en          TEXT    NOT NULL,
    nombre_cifrado     TEXT    NOT NULL,
    email_cifrado      TEXT    NOT NULL,
    telefono_cifrado   TEXT    NOT NULL,
    direccion_cifrada  TEXT    NOT NULL,
    subtotal_centimos  INTEGER NOT NULL CHECK (subtotal_centimos >= 0),
    descuento_centimos INTEGER NOT NULL DEFAULT 0 CHECK (descuento_centimos >= 0),
    total_centimos     INTEGER NOT NULL CHECK (total_centimos >= 0),
    referencia_pago    TEXT    NOT NULL,
    -- Código único de cada formulario de checkout: impide pedidos duplicados
    -- si se pulsa "Confirmar" varias veces (capítulo 9.1 de la UD4).
    token_envio        TEXT    UNIQUE,
    dias_autonomia     INTEGER NOT NULL DEFAULT 3,
    adultos            INTEGER NOT NULL DEFAULT 0,
    ninos              INTEGER NOT NULL DEFAULT 0,
    ancianos           INTEGER NOT NULL DEFAULT 0,
    bebes              INTEGER NOT NULL DEFAULT 0,
    mascotas           INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS lineas_pedido (
    id                        INTEGER PRIMARY KEY,
    pedido_id                 INTEGER NOT NULL REFERENCES pedidos(id) ON DELETE CASCADE,
    kit_id                    INTEGER NOT NULL REFERENCES kits(id),
    cantidad                  INTEGER NOT NULL CHECK (cantidad > 0),
    precio_unitario_centimos  INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS administradores (
    id             INTEGER PRIMARY KEY,
    usuario        TEXT NOT NULL UNIQUE,
    hash_password  TEXT NOT NULL,
    -- 'coordinador_pc' (Protección Civil) o 'almacen' (Administrador de Almacén)
    rol            TEXT NOT NULL CHECK (rol IN ('coordinador_pc', 'almacen'))
);

-- Registro de auditoría: quién hizo qué en el panel de Protección Civil.
CREATE TABLE IF NOT EXISTS auditoria (
    id         INTEGER PRIMARY KEY,
    creado_en  TEXT NOT NULL,
    usuario    TEXT NOT NULL,
    accion     TEXT NOT NULL,
    kit_id     INTEGER REFERENCES kits(id),
    cantidad   INTEGER,
    detalle    TEXT NOT NULL DEFAULT ''
);

-- Ajustes globales, por ejemplo si la Alerta Roja está activa.
CREATE TABLE IF NOT EXISTS ajustes (
    clave  TEXT PRIMARY KEY,
    valor  TEXT NOT NULL
);
