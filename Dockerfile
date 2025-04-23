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
    apt-get install -y \
    # --no-install-recommends \                                                                         
    gdal-bin \                                                                                                           
    libgdal-dev \                                                                                                        
    libspatialite-dev \                                                                                                  
    libsqlite3-dev \
    curl \
    ca-certificates \
    build-essential \
    libsqlite3-mod-spatialite \
    sqlite3 \
    dos2unix \
    # Clean up APT cache to save space                                                                                   
    && apt-get clean
    # && rm -rf /var/lib/apt/lists/*                                                                      

# Download and install uv
ADD https://astral.sh/uv/install.sh /uv-installer.sh
RUN chmod +x /uv-installer.sh && \
    /uv-installer.sh && \
    rm /uv-installer.sh

# Set uv environment variables
ENV UV_LINK_MODE=copy
ENV PATH="/root/.local/bin/:$PATH"
ENV UV_COMPILE_BYTECODE=1


# Copy dependency files
COPY pyproject.toml uv.lock ./

# Install dependencies using uv
RUN uv sync  --frozen 

# Copy the application code into the container
COPY ./planning ./planning
COPY entrypoint.sh /entrypoint.sh

# Make the entrypoint script executable and ensure correct line endings
RUN chmod +x /entrypoint.sh && dos2unix /entrypoint.sh

# Expose the port the app runs on (Django default is 8000)
EXPOSE 8000

# Define the entrypoint script to run migrations and then the main command
ENTRYPOINT ["/entrypoint.sh"]

# Default command to run when the container starts
CMD ["/root/.local/bin/uv", "run", "planning/manage.py", "runserver", "0.0.0.0:8000"]

