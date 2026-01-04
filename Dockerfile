# Use an official Python runtime as a parent image
FROM python:3.10-slim

# Set the working directory in the container
WORKDIR /app

# Install system dependencies (needed for audio processing libs)
RUN apt-get update && apt-get install -y \
    build-essential \
    libsndfile1 \
    ffmpeg \
    git \
    && rm -rf /var/lib/apt/lists/*

# Copy the requirements file into the container at /app
COPY requirements.txt /app/

# Install any needed packages specified in requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

# Copy the current directory contents into the container at /app
# We assume the build context is the VibeVoice root
COPY . /app

# Install the VibeVoice package in editable mode (or standard mode)
RUN pip install -e .

# Expose port 3000 for the app
EXPOSE 3000

# Define environment variables
ENV MODEL_PATH=/app/models/VibeVoice-Realtime-0.5B
ENV MODEL_DEVICE=cpu
# For GPU support, you would use:
# ENV MODEL_DEVICE=cuda

# Run the application
CMD ["python", "demo/vibevoice_realtime_demo.py", "--port", "3000", "--device", "cpu", "--model_path", "models/VibeVoice-Realtime-0.5B"]
