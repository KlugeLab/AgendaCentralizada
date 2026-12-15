-- Ejecutar con psql y un administrador de PostgreSQL sobre una instalación nueva.
-- La contraseña se captura de manera interactiva. No se registra en el script.
\set ON_ERROR_STOP on
CREATE ROLE agenda_app_local LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE;
\password agenda_app_local
CREATE DATABASE agenda_local OWNER agenda_app_local ENCODING 'UTF8' TEMPLATE template0;
