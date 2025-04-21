#!/bin/sh                                                                                                                
# Exit immediately if a command exits with a non-zero status.                                                            
set -e                                                                                                                   
                                                                                                                         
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
