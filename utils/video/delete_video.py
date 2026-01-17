import httpx
from app.core.config import settings
from app.core.logging import logger
from app.utils.constants import MAIN_APP_URL


def delete_video(video_id: str):
    url = f"{MAIN_APP_URL}/videos/{video_id}"

    headers = {
        "Authorization": f"Bearer {settings.VIDEO_PROCESSOR_TOKEN}",
    }

    response = httpx.delete(url, headers=headers)

    if response.status_code == 200:
        logger.info(f"Video deleted: {response.status_code} {response.text}")
    
    else:
        logger.error(f"Failed to delete video: {response.status_code} {response.text}")
        response.raise_for_status()
