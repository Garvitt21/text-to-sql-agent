-- Run as a superuser against the "shop" database, after loading the tables.
-- The agent only ever connects as readonly_agent.
CREATE ROLE readonly_agent LOGIN PASSWORD 'readonly_pw';
GRANT CONNECT ON DATABASE shop TO readonly_agent;
GRANT USAGE ON SCHEMA public TO readonly_agent;
GRANT SELECT ON ALL TABLES IN SCHEMA public TO readonly_agent;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT ON TABLES TO readonly_agent;
ALTER ROLE readonly_agent SET default_transaction_read_only = on;
ALTER ROLE readonly_agent SET statement_timeout = '10s';
