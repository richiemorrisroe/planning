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
    # Clean up APT cache to save space                                                                                   
    && apt-get clean && rm -rf /var/lib/apt/lists/*                                                                      
                                                                                                                         
# Install uv globally in the container                                                                                   
RUN curl -LsSf https://astral.sh/uv/install.sh | sh                                                                      
# Add uv's default installation directory to the PATH                                                                    
ENV PATH="/root/.cargo/bin:$PATH"                                                                                        
                                                                                                                         
# Copy only the dependency definition files first to leverage Docker cache                                               
COPY pyproject.toml uv.lock* ./                                                                                          
# Use uv.lock* in case the file doesn't exist yet                                                                        
                                                                                                                         
# Install Python dependencies using uv                                                                                   
# --system: Install into the system Python environment within the container                                              
# --no-cache: Avoid caching downloads during the build to keep the layer smaller                                         
# Use sync if uv.lock exists and is preferred, otherwise install from pyproject.toml                                     
# RUN if [ -f uv.lock ]; then uv sync --system --no-cache; else uv pip install --system --no-cache -r pyproject.toml; fi 
# Simpler approach if lock file isn't strictly required during build:                                                    
RUN uv pip install --system --no-cache --requirement pyproject.toml                                                      
                                                                                                                         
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
