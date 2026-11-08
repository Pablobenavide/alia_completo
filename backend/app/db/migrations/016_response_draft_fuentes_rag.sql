-- 016_response_draft_fuentes_rag.sql
-- Almacena las fuentes estructuradas consultadas por el motor RAG
-- (Norma Nacional, Norma Interna, Base Relacional de Cuentas y Operaciones)

ALTER TABLE response_draft ADD COLUMN IF NOT EXISTS fuentes_rag JSONB;
COMMENT ON COLUMN response_draft.fuentes_rag IS 'Fuentes consultadas por el RAG: norma nacional, norma interna y base relacional de cuentas/operaciones';
