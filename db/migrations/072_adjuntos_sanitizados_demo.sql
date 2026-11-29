ALTER TABLE core.ticket_attachments
    DROP CONSTRAINT att_escaneo_chk,
    DROP CONSTRAINT att_confirmado_chk,
    ADD CONSTRAINT att_escaneo_chk
        CHECK (escaneo IN ('pendiente', 'limpio', 'infectado', 'sanitizado')),
    ADD CONSTRAINT att_confirmado_chk
        CHECK (NOT confirmado OR escaneo IN ('limpio', 'sanitizado'));

COMMENT ON CONSTRAINT att_escaneo_chk ON core.ticket_attachments IS
    'El estado sanitizado identifica imágenes recodificadas en el entorno de demostración.';
COMMENT ON CONSTRAINT att_confirmado_chk ON core.ticket_attachments IS
    'La confirmación requiere escaneo limpio o recodificación de una imagen de demostración.';
