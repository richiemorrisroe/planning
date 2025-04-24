#!/bin/sh
echo "Waiting for database to be ready..."
# In a real setup with an external DB, you might add a wait loop here.
# For SQLite, this isn't strictly necessary, but good practice.

echo "Running Database Migrations..."
# Run migrations directly with python
/root/.local/bin/uv run planning/manage.py makemigrations

/root/.local/bin/uv run planning/manage.py migrate --noinput

echo "Running tests"

/root/.local/bin/uv run pytest planning


# Check if the first argument is 'import_parquet'
if [ "$1" = "import_parquet" ]; then
    echo "Running import_parquet command..."
    # Shift the arguments so 'import_parquet' is removed
    shift
    # Execute the import_parquet management command with the remaining arguments
    /root/.local/bin/uv run planning/manage.py import_parquet "$@"
    echo "import_parquet command finished."
else
    # Original startup sequence
    echo "Waiting for database to be ready..."
    # In a real setup with an external DB, you might add a wait loop here.
    # For SQLite, this isn't strictly necessary, but good practice.

    echo "Running Database Migrations..."
    # Run migrations directly with python
    /root/.local/bin/uv run planning/manage.py makemigrations
    /root/.local/bin/uv run planning/manage.py migrate --noinput

    echo "Running tests"
    /root/.local/bin/uv run pytest planning

    echo "Starting Server..."
    # Execute the command passed as arguments to this script (which is the CMD from Dockerfile)
    exec "$@"
fi
=======

# Check if the first argument is 'import_parquet'
if [ "$1" = "import_parquet" ]; then
    echo "Running import_parquet command..."
    # Shift the arguments so 'import_parquet' is removed
    shift
    # Execute the import_parquet management command with the remaining arguments
    /root/.local/bin/uv run planning/manage.py import_parquet "$@"
    echo "import_parquet command finished."
else
    # Original startup sequence
    echo "Waiting for database to be ready..."
    # In a real setup with an external DB, you might add a wait loop here.
    # For SQLite, this isn't strictly necessary, but good practice.

    echo "Running Database Migrations..."
    # Run migrations directly with python
    /root/.local/bin/uv run planning/manage.py makemigrations
    /root/.local/bin/uv run planning/manage.py migrate --noinput

    echo "Running tests"
    /root/.local/bin/uv run pytest planning

    echo "Starting Server..."
    # Execute the command passed as arguments to this script (which is the CMD from Dockerfile)
    exec "$@"
fi
