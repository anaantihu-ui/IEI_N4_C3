-- Script 2: Creación de usuario y asignación de permisos
-- Solo para demostración LOCAL. Coincide con .env público requerido en la entrega.
-- Para claves privadas usar .env.local, excluido de Git.
-- No consulta ni modifica la base de datos incidencias.

CREATE USER IF NOT EXISTS 'voluntariados_app'@'127.0.0.1' IDENTIFIED BY 'demo_voluntariados2026';
CREATE USER IF NOT EXISTS 'voluntariados_app'@'localhost' IDENTIFIED BY 'demo_voluntariados2026';

GRANT SELECT, INSERT, UPDATE, DELETE, CREATE, ALTER, DROP, INDEX, REFERENCES
    ON `voluntariados`.* TO 'voluntariados_app'@'127.0.0.1';

GRANT SELECT, INSERT, UPDATE, DELETE, CREATE, ALTER, DROP, INDEX, REFERENCES
    ON `voluntariados`.* TO 'voluntariados_app'@'localhost';

FLUSH PRIVILEGES;

SHOW GRANTS FOR 'voluntariados_app'@'127.0.0.1';
SHOW GRANTS FOR 'voluntariados_app'@'localhost';
