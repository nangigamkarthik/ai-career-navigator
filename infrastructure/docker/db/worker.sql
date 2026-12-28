-- Run on existing volumes too. The migration role cannot create logins.
\getenv worker_password WORKER_PASSWORD
SELECT NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'navigator_worker') AS missing \gset
\if :missing
    CREATE ROLE navigator_worker LOGIN PASSWORD :'worker_password';
\endif
GRANT CONNECT ON DATABASE navigator TO navigator_worker;
GRANT USAGE ON SCHEMA public TO navigator_worker;
