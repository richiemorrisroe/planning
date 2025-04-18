# Use an official Python runtime as a parent image                                                                       
# Choose a version compatible with your pyproject.toml (>=3.12)                                                          
# Using bookworm which has recent versions of GDAL/SpatiaLite available                                                  
FROM python:3.12-slim-bookworm                                                                                           
                                                                                                                         
# Set environment variables                                                                                              
# Prevents Python from writing pyc files to disc                                                                         
ENV PYTHONDONTWRITEBYTECODE 1                                                                                            
# Ensures Python output is sent straight to terminal without buffering                                                   
ENV PYTHONUNBUFFERED 1                                                                                                   
                                                                                                                         
# Set the working directory in the container                                                                             
WORKDIR /app                                                                                                             
                                                                                                                         
# Install system dependencies required by GDAL and SpatiaLite                                                            
# - gdal-bin: Provides GDAL command-line utilities                                                                       
# - libgdal-dev: Provides GDAL development headers and libraries needed for the Python GDAL package                      
# - libspatialite-dev: Provides SpatiaLite development headers and libraries                                             
# - libsqlite3-dev: SQLite development headers (sometimes needed by SpatiaLite or other packages)                        
# We combine update, install, and clean in one RUN layer to reduce image size                                            
RUN apt-get update && \                                                                                                  
    apt-get install -y --no-install-recommends \                                                                         
    gdal-bin \                                                                                                           
    libgdal-dev \                                                                                                        
    libspatialite-dev \                                                                                                  
    libsqlite3-dev \
    curl ca-certificates \
    # Clean up APT cache to save space                                                                                   
    && apt-get clean && rm -rf /var/lib/apt/lists/*                                                                      

ADD https://astral.sh/uv/install.sh /uv-installer.sh

# Run the installer then remove it
RUN sh /uv-installer.sh && rm /uv-installer.sh

ENV UV_LINK_MODE=copy
ENV PATH="/root/.local/bin/:$PATH"
ENV UV_COMPILE_BYTECODE=1
                                                                                                                        
    # Install uv globally in the container
RUN --mount=type=cache,target=/root/.cache/uv \
    --mount=type=bind,source=uv.lock,target=uv.lock \
    --mount=type=bind,source=pyproject.toml,target=pyproject.toml \
    uv sync --frozen  --no-dev   


                                                                                                                         
# Copy the rest of the application code into the container                                                               
# Copy the Django project directory                                                                                      
COPY ./planning ./planning                                                                                               
# Copy the manage.py script                                                                                              
# COPY ./manage.py ./manage.py                                                                                             
# Copy the entrypoint script (we'll create this next)                                                                    
COPY entrypoint.sh /entrypoint.sh                                                                                      
                                                                                                                         
# Make the entrypoint script executable                                                                                  
RUN chmod +x /entrypoint.sh                                                                                              
                                                                                                                         
# Expose the port the app runs on (Django default is 8000)                                                               
EXPOSE 8000                                                                                                              
                                                                                                                         
# Define the entrypoint script to run migrations and then the main command                                               
ENTRYPOINT ["/entrypoint.sh"]                                                                                            
                                                                                                                         
# Default command to run when the container starts                                                                       
# Runs the Django development server, listening on all interfaces within the container                                   
CMD ["uv", "run", "python", "planning/manage.py", "runserver", "0.0.0.0:8000"]    
