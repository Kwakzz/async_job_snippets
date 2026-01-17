# Wonderspaced Background Service

This is the video processing service for Wonderspaced.

---

## 📂 Table of Contents

- [Features](#features)
- [Tech Stack](#tech-stack)
- [Project Structure](#project-structure)
- [Setup Instructions](#setup-instructions)
- [Security Measures](#security-measures)
- [Deployment](#deployment)
- [Future Enhancements](#future-enhancements)

---

## 📚 Features

### Video Processing

- Receives a payload from the main app containing the video URL and video ID
- Downloads the video from GCS
- Extracts metadata from the video (duration, file size, file extension)
- Compresses the video to a lower resolution and bitrate
- Generates HLS (HTTP Live Streaming) for the video
- Uploads the HLS files to S3
- Stores the metadata (video_id, duration, file_size, file_extension, hls_url, variants) in the main app's database. `variants` is a list of dictionaries containing the variant information for each variant of the video.

### Error Handling

- The service has error handling in place to handle any errors that may occur during the processing of eBooks and videos.
- If an error occurs, the service will log the error, delete the temporary files, and make a request to the main app to delete the metadata from the main app's database to prevent any data inconsistencies.

---

## 🛠️ Tech Stack

- FastAPI
- Google Cloud Storage
- AWS S3
- AWS Polly
- gTTS

---

## 📂 Project Structure

```
background_service/
├── app/
│   ├── api/
│   │   ├── v1/
│   │   │   ├── routers/
│   │   │   │   ├── cloud_tasks.py
│   ├── core/
│   │   ├── config.py
│   │   ├── logging.py
│   │   └── settings.py
│   ├── tests/
│   ├── utils/
│   │   ├──video/
│   │   │   ├── compress_video.py
│   │   │   ├── delete_video.py
│   │   │   ├── extract_metadata.py
│   │   │   ├── generate_hls.py
│   │   │   ├── process_video.py
│   │   │   ├── store_video_metadata.py
│   │   └── s3.py
│   │   └── gcs.py
│   │   └── constants.py
│   └── main.py
├── .gitignore
├── .dockerignore
├── cloudbuild.yaml
├── Dockerfile
├── README.md
└── requirements.txt
```

---

## 📦 Setup Instructions

### 1. Clone the repository
```bash
git clone https://github.com/wonderspaced/background_service.git
```

### 2. Create a virtual environment
```bash
pip install virtualenv
python<version> -m venv <virtual-environment-name>
source <virtual-environment-name>/bin/activate
```

### 3. Install requirements.

```bash
pip install --no-cache-dir -r requirements.txt
```

### 4. Authenticate to Google Cloud
```bash
gcloud auth login
```

### 5. Authenticate with application-default
```bash
gcloud auth application-default login
```

### 6. Set the project ID
```bash
gcloud config set project <project-id>
```

### 7. Set quota project
```bash
gcloud auth application-default set-quota-project <project-id>
```

### 8. Run the service
```bash
python app/main.py
```

The Google Authentication is required to access the Google Cloud Storage, Google Cloud Tasks and Google Secret Manager.

---

## Security Measures

- Use Google Secret Manager to store sensitive information.
- Implement rate limiting to prevent abuse.

## Deployment

Once authenticated with application-default, and the project ID and quota project are set, run the following command to deploy the service:

In development environment (dev branch):

```bash
gcloud builds submit --config cloudbuild.dev.yaml .
```

In production environment (main branch):

```bash
gcloud builds submit --config cloudbuild.prod.yaml .
```

This will build the image and deploy it to Google Cloud Run.

---

## Future Enhancements

- Add support for more file formats.
- Add support for more languages in TTS.
- Add support for more video resolutions.
- Add subtitles to videos.