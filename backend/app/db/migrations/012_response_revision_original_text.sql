-- HU-24: Registro de texto original y final en revisiones de respuesta
ALTER TABLE response_revision
    ADD COLUMN IF NOT EXISTS original_text TEXT;

ALTER TABLE response_revision
    ADD COLUMN IF NOT EXISTS final_text TEXT;
