# Base image (Use slim for smaller size)
FROM python:3.11-slim

# Set the working directory inside the container
WORKDIR /app

# Install system dependencies and FFmpeg
RUN apt-get update && apt-get install -y \
    gcc \
    libpq-dev \
    ffmpeg \
    libx265-dev \
    libvpx-dev \
    libmp3lame-dev \
    libopus-dev \
    libavcodec-dev \
    libavformat-dev \
    libavutil-dev \
    libswscale-dev \
    libavfilter-dev \
    && rm -rf /var/lib/apt/lists/*

# Check if ffmpeg is installed (for debugging)
RUN ffmpeg -version

# Copy only requirements file for caching purposes
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy the application files
COPY . .

# Ensure Python can find the app package
ENV PYTHONPATH=/app

# Make ENTRYPOINT always be "python main.py"
ENTRYPOINT ["python", "main.py"]

# Default arguments (can be overridden by Cloud Run)
CMD []