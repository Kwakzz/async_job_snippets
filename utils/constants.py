from enum import Enum
from pathlib import Path

import boto3
from boto3.s3.transfer import S3Transfer

from app.core.config import settings


class FileExtension(Enum):
    PNG = "png"
    JPG= "jpg"
    JPEG= "jpeg"
    MP4 = "mp4"
    EPUB = "epub"
    PDF = "pdf"
    DOCX = "docx"


TEMP_FOLDER = Path("/tmp")
TEMP_FOLDER.mkdir(exist_ok=True)

HLS_TEMP_FOLDER = TEMP_FOLDER / "hls"
VIDEO_TEMP_FOLDER = TEMP_FOLDER / "videos"
AUDIO_TEMP_FOLDER = TEMP_FOLDER / "audios"
COMPRESSED_VIDS_TEMP_FOLDER = TEMP_FOLDER / "compressed_vids"
SUBTITLES_TEMP_FOLDER = TEMP_FOLDER / "subtitles"
S3_HLS_FOLDER = "hls"


MAIN_APP_URL = f"https://app.com"


s3_client = boto3.client(
    "s3",
    aws_access_key_id=settings.S3_USER_SECRET_ACCESS_KEY_ID,
    aws_secret_access_key=settings.S3_USER_SECRET_ACCESS_KEY
)

s3_transfer = S3Transfer(s3_client)