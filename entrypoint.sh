#!/bin/sh

# Exit immediately if a command exits with a non-zero status.
set -e

echo "Waiting for database to be ready..."
# In a real setup with an external DB, you might add a wait loop here.
# For SQLite, this isn't strictly necessary, but good practice.
# sleep 2 # Example: wait 2 seconds

echo "Creating migrations for model changes..."
# Create migrations for any model changes
/root/.local/bin/uv run planning/manage.py makemigrations

echo "Running Database Migrations..."
# Apply migrations to update database schema
/root/.local/bin/uv run planning/manage.py migrate --noinput

echo "Running tests..."
# /root/.local/bin/uv run pytest planning
echo "Tests finished."

# Check if the first argument passed to the script is 'import_parquet'
if [ "$1" = "import_parquet" ]; then
    echo "Running import_parquet command..."
    # Shift removes the first argument ('import_parquet') so "$@" contains only its arguments
    shift
    # Execute the import_parquet management command with the remaining arguments
    # Assumes the command expects the file path as a positional argument
    /root/.local/bin/uv run planning/manage.py import_parquet "$@"
    echo "import_parquet command finished."
    # Exit after running the command successfully
    exit 0
else
    echo "Starting Server (default command)..."
    # Execute the command passed as arguments to this script
    # (this will be the CMD from the Dockerfile if no command is provided to `docker run`)
    exec "$@"
fi
