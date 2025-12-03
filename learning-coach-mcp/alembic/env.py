from logging.config import fileConfig

from sqlalchemy import engine_from_config
from sqlalchemy import pool

from alembic import context
import os
from dotenv import load_dotenv

# this is the Alembic Config object, which provides
# access to the values within the .ini file in use.
config = context.config

# Interpret the config file for Python logging.
# This line sets up loggers basically.
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# add your model's MetaData object here
# for 'autogenerate' support
# from myapp import mymodel
# target_metadata = mymodel.Base.metadata
target_metadata = None

# other values from the config, defined by the needs of env.py,
# can be acquired:
# my_important_option = config.get_main_option("my_important_option")
# ... etc.

load_dotenv()

def get_url():
    url = os.getenv("DATABASE_URL")
    if not url:
        return "postgresql://user:pass@localhost/dbname" # Default or error
    # asyncpg url needs to be handled if we were using async engine, but here we use standard sync engine for migrations
    # However, alembic often uses psycopg2 by default.
    # If DATABASE_URL starts with postgresql+asyncpg, we might need to change it for alembic or install asyncpg dialect.
    # For simplicity, we assume the URL is compatible or we strip async driver if needed.
    # Usually standard postgresql:// is fine with psycopg2 (which we need to make sure is available or use what we have).
    # Since we are running in an environment where we might only have asyncpg, we might need to install psycopg2-binary
    # or use async alembic.
    # But wait, requirements.txt only has asyncpg.
    # To run migrations synchronously (simplest), we need a sync driver (psycopg2 or pg8000).
    # Or we use async alembic env.

    # Actually, simplest is to just use 'psql' as fallback if dependencies are messy,
    # but the prompt asked for alembic support.
    # I will assume the environment allows installing what's in requirements.
    # I should add 'psycopg2-binary' to requirements if I want standard alembic to work easily.
    # Or I configure this env.py to use asyncpg.
    return url

def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode.

    This configures the context with just a URL
    and not an Engine, though an Engine is acceptable
    here as well.  By skipping the Engine creation
    we don't even need a DBAPI to be available.

    Calls to context.execute() here emit the given string to the
    script output.

    """
    url = get_url()
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations in 'online' mode.

    In this scenario we need to create an Engine
    and associate a connection with the context.

    """

    # For now, let's just try to use the URL provided.
    # If it fails due to missing driver, we might need to adjust.
    # But standard python:3.11-slim usually allows installing psycopg2-binary.
    # I will add psycopg2-binary to requirements just in case for migrations.
    configuration = config.get_section(config.config_ini_section)
    configuration["sqlalchemy.url"] = get_url()

    connectable = engine_from_config(
        configuration,
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection, target_metadata=target_metadata
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
