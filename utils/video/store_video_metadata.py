import requests
from app.core.config import settings
from app.core.logging import logger
from app.utils.constants import MAIN_APP_URL


def store_video_metadata(
    video_id: str, 
    hls_url: str, 
    duration: int, 
    variants: list
):
    """
    Sends processed video metadata to the main backend for storage.
    """
    token = settings.VIDEO_PROCESSOR_TOKEN
    backend_url = f"{MAIN_APP_URL}/videos/store-metadata"

    if not token or not backend_url:
        raise Exception("Missing VIDEO_METADATA_SECRET or MAIN_BACKEND_URL")

    payload = {
        "video_id": video_id,
        "hls_url": hls_url,
        "duration": duration,
        "variants": variants,  # List of [resolution, bitrate, url]
    }

    headers = {
        "Authorization": f"Bearer {token}"
    }

    response = requests.post(backend_url, json=payload, headers=headers)

    if response.status_code != 200:
        logger.error(f"Failed to store video metadata: {response.status_code} - {response.text}")
        raise Exception(f"Failed to store metadata: {response.status_code} - {response.text}")
    
    else:
        logger.info(f"Video metadata stored: {response.status_code} - {response.text}")
