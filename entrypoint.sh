#!/bin/sh                                                                                                                
# Exit immediately if a command exits with a non-zero status.                                                            
set -e                                                                                                                   
                                                                                                                         
echo "Waiting for database to be ready..."                                                                               
# In a real setup with an external DB, you might add a wait loop here.                                                   
# For SQLite, this isn't strictly necessary, but good practice.                                                          
                                                                                                                         
echo "Running Database Migrations..."                                                                                    
# Use uv to run the migrate command                                                                                      
# --noinput prevents it from asking interactive questions                                                                
uv run python planning/manage.py migrate --noinput                                                                       
                                                                                                                         
echo "Starting Server..."                                                                                                
# Execute the command passed as arguments to this script (which is the CMD from Dockerfile)                              
exec "$@"                                            
