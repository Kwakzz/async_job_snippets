import json
import os
from pathlib import Path
from urllib.parse import urlparse, unquote

from app.core.logging import logger
from app.core.config import settings

import requests
from pathlib import Path

from google.cloud import storage
from google.oauth2 import service_account


GCS_PUBLIC_OBJECT_BASE_URL = "https://storage.googleapis.com/"


def convert_gcs_public_url_to_gsutil_uri(gcs_public_url: str) -> str:
    """Convert a GCS public URL to a gs:// format URL, handling URL-encoded characters.
    
    Args:
        gcs_public_url: The public URL of the GCS object (https://storage.googleapis.com/...)
        
    Returns:
        str: The gs:// URL with URL-encoded characters properly decoded
    """
    
    try:
        if not gcs_public_url.startswith("https://storage.googleapis.com/"):
            raise ValueError("Invalid GCS public URL format")
        
        # Remove the base URL and split into bucket and path
        path = gcs_public_url.replace("https://storage.googleapis.com/", "")
        parts = path.split("/", 1)
    
        if len(parts) == 2:
            bucket_name, blob_path = parts
            # Decode URL-encoded characters in the path
            blob_path = unquote(blob_path)
            return f"gs://{bucket_name}/{blob_path}"
        else:
            # Just a bucket name
            return f"gs://{parts[0]}"
    
    except Exception as e:
        logger.error(f"Error converting GCS public URL to blob URL: {str(e)}", exc_info=True)
        raise


def upload_file_to_gcs(
    file_obj,  # file-like object (e.g., open(path, 'rb'))
    folder: str,
    file_name: str,
    bucket_name: str
) -> str:
    """
    Upload a file-like object to GCS and return its public URL.

    Args:
        file_obj (IO): File-like object to be uploaded (opened in binary mode).
        folder (str): Folder in the bucket.
        file_name (str): Name to assign to the file in GCS.
        bucket_name (str): GCS bucket name.

    Returns:
        str: Public URL to the uploaded file.
    """
    try:
        storage_client = storage.Client()
        bucket = storage_client.bucket(bucket_name)

        blob_path = f"{folder}/{file_name}"
        blob = bucket.blob(blob_path)

        file_obj.seek(0)
        blob.upload_from_file(file_obj)
        blob.make_public()

        return blob.public_url

    except Exception as e:
        logger.error("Failed to upload file to GCS.", exc_info=True)
        raise
    

def delete_blob_from_gcs(blob_public_url: str) -> None:
    """Delete from blob from GCS by getting the blob and bucket names from its public GCS URL.

    Args:
        blob_public_url (str): Blob's public URL

    Raises:
        ValueError: GCS public URL format is invalid. Appropriate format is "https://storage.googleapis.com/{bucket_name}/{folder}/{filename}"
    """
    
    try:
        storage_client = storage.Client()
        parsed_url = urlparse(blob_public_url)
        
        # Extract bucket name & blob path
        path_parts = parsed_url.path.lstrip("/").split("/", 1)
        if len(path_parts) < 2:
            raise ValueError(f"Invalid GCS URL format: {blob_public_url}")

        bucket_name, blob_name = path_parts
        bucket = storage_client.bucket(bucket_name)
        blob = bucket.blob(blob_name)

        logger.info(f"Deleting: {bucket_name}/{blob_name}")

        if blob.exists():
            blob.delete()
            logger.info(f"File {blob_name} deleted from {bucket_name}.")
        else:
            logger.info(f"File {blob_name} not found in {bucket_name}.")

    except Exception as e:
        logger.error(f"Error deleting blob: {e}")
        raise 


def download_file_from_gcs(
    public_gcs_url: str, 
    local_path: str
)-> str:
    """Downloads a file from a public GCS URL to local storage (synchronous).

    Args:
        public_gcs_url (str): File's public GCS URL
        local_path (str): Path the downloaded file should be stored in.

    Returns:
        str: Path the downloaded file is stored in.
    """

    try:
        response = requests.get(public_gcs_url, stream=True, timeout=600) 
        response.raise_for_status()  

        # Create necessary directories
        Path(local_path).parent.mkdir(parents=True, exist_ok=True)

        with open(local_path, "wb") as f:  
            for chunk in response.iter_content(chunk_size=8192): 
                f.write(chunk)

        return local_path

    except requests.exceptions.RequestException as e:
        logger.error(f"Error downloading from GCS: {str(e)}", exc_info=True)
        raise

    except Exception as e:
        logger.error(f"Error downloading from GCS: {str(e)}", exc_info=True)
        raise
    
    
def get_file_metadata_from_gcs_public_url(gcs_public_url: str)-> dict:
    """Retrieves file metadata (name, extension, size) from a public GCS URL.

    Args:
        gcs_url (str): The public GCS URL of the file

    Raises:
        ValueError: If GCS URL format is invalid.
        FileNotFoundError: If GCS object not found.

    Returns:
        dict: Contains the following keys: name, extension and size
    """

    try:
        storage_client = storage.Client()
        parsed_url = urlparse(gcs_public_url)
        # Extract bucket name & blob path
        path_parts = parsed_url.path.lstrip("/").split("/", 1)
        if len(path_parts) < 2:
            raise ValueError(f"Invalid GCS URL format: {gcs_public_url}")

        bucket_name, blob_name = path_parts
        bucket = storage_client.bucket(bucket_name)
        blob = bucket.blob(blob_name)

        if not blob.exists():
            raise FileNotFoundError(f"GCS object not found: {gcs_public_url}")
        
        blob.reload()

        file_name = os.path.basename(blob_name)
        file_extension = os.path.splitext(file_name)[1].lstrip(".").lower()
        file_size = blob.size

        return {
            "name": file_name,
            "extension": file_extension,
            "size": file_size,
        }

    except ValueError as e:
        logger.error(f"Invalid GCS URL: {e}")
        raise
    
    except FileNotFoundError as e:
        logger.error(e)
        raise
    
    except Exception as e:
        logger.error(f"Unexpected error retrieving GCS metadata: {str(e)}")
        raise