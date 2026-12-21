\getenv migration_password MIGRATION_PASSWORD
\getenv app_password APP_PASSWORD
CREATE ROLE navigator_migrate LOGIN PASSWORD :'migration_password';
CREATE ROLE navigator_app LOGIN PASSWORD :'app_password';
REVOKE ALL ON DATABASE navigator FROM PUBLIC;
GRANT CONNECT ON DATABASE navigator TO navigator_migrate, navigator_app;
REVOKE ALL ON SCHEMA public FROM PUBLIC;
GRANT USAGE, CREATE ON SCHEMA public TO navigator_migrate;
GRANT USAGE ON SCHEMA public TO navigator_app;
