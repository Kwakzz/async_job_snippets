from google.cloud import videointelligence
from google.oauth2 import service_account

import datetime

from app.core.logging import logger
from app.core.config import settings
from app.utils.constants import SUBTITLES_TEMP_FOLDER

import os
import json


storage_admin_sa_key_json_str = settings.STORAGE_ADMIN_SERVICE_ACCOUNT_KEY
storage_admin_sa_info = json.loads(storage_admin_sa_key_json_str)
storage_admin_sa_credentials = service_account.Credentials.from_service_account_info(storage_admin_sa_info)


def format_time(seconds):
    try:
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        millis = int((seconds - int(seconds)) * 1000)
        return f"{hours:02}:{minutes:02}:{secs:02},{millis:03}"
    except Exception as e:
        logger.error("Error formatting time", exc_info=True)
        raise


def transcribe_video(
    video_id: str,
    gcs_uri: str
) -> str:
    """
    Transcribes the audio from a video file stored in Google Cloud Storage and generates subtitles in SRT format.
    Args:
        video_id (str): Unique identifier for the video, used to name the output subtitle file.
        gcs_uri (str): Google Cloud Storage URI of the video to be transcribed (e.g., 'gs://bucket_name/video.mp4').
    Returns:
        str: Local file path to the generated SRT subtitle file.
    Raises:
        Exception: If an error occurs during the transcription or subtitle generation process.
    Notes:
        - Uses Google Cloud Video Intelligence API for speech transcription.
        - Subtitles are saved in a temporary folder defined by SUBTITLES_TEMP_FOLDER.
        - The function logs progress and errors using the logger.
    """
    try:
        client = videointelligence.VideoIntelligenceServiceClient(
            credentials=storage_admin_sa_credentials,
        )

        features = [videointelligence.Feature.SPEECH_TRANSCRIPTION]

        config = videointelligence.SpeechTranscriptionConfig(
            language_code="en-US",
            enable_automatic_punctuation=True
        )

        video_context = videointelligence.VideoContext(speech_transcription_config=config)

        operation = client.annotate_video(
            request={
                "features": features,
                "input_uri": gcs_uri, # transcription allows only videos stored in GCS bucket and uses gsutil URI.
                "video_context": video_context,
            }
        )

        logger.info("Processing video...")
        result = operation.result(timeout=600)

        # Extract transcription
        annotations = result.annotation_results[0]
        srt_output = ""
        counter = 1

        for speech_transcription in annotations.speech_transcriptions:
            for alternative in speech_transcription.alternatives:
                for i, word_info in enumerate(alternative.words):
                    if i % 10 == 0:
                        start_time = word_info.start_time.total_seconds()
                    end_time = word_info.end_time.total_seconds()

                sentence = alternative.transcript.strip()
                srt_output += f"{counter}\n"
                srt_output += f"{format_time(start_time)} --> {format_time(end_time)}\n"
                srt_output += f"{sentence}\n\n"
                counter += 1

        local_subtitle_path = os.path.join(SUBTITLES_TEMP_FOLDER, f"{video_id}.srt")
        with open(local_subtitle_path, "w", encoding="utf-8") as f:
            f.write(srt_output)

        logger.info(f"Transcription completed. Subtitles saved to {local_subtitle_path}")
 
        return local_subtitle_path
        
    except Exception as e:
        logger.error(f"Error generating subtitles: {str(e)}", exc_info=True)
        raise