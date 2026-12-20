-- El diario de operaciones es también el almacén inmutable de productos.
CREATE SCHEMA IF NOT EXISTS ssdm;
CREATE TABLE IF NOT EXISTS ssdm.runs (
 id UUID PRIMARY KEY, owner_id TEXT NOT NULL, idem TEXT NOT NULL, created DOUBLE PRECISION NOT NULL,
 state JSONB NOT NULL, UNIQUE(owner_id,idem)
);
CREATE TABLE IF NOT EXISTS ssdm.operations (
 run_id UUID REFERENCES ssdm.runs(id), op_key TEXT NOT NULL, seq INTEGER NOT NULL,
 result JSONB NOT NULL, PRIMARY KEY(run_id,op_key), UNIQUE(run_id,seq)
);
CREATE TABLE IF NOT EXISTS ssdm.events (
 run_id UUID REFERENCES ssdm.runs(id), seq INTEGER NOT NULL, payload JSONB NOT NULL,
 PRIMARY KEY(run_id,seq)
);
CREATE TABLE IF NOT EXISTS ssdm.queue (
 id INTEGER PRIMARY KEY, busy_until DOUBLE PRECISION NOT NULL
);
INSERT INTO ssdm.queue VALUES (1,0) ON CONFLICT DO NOTHING;
