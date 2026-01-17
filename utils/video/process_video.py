import os
import shutil
from moviepy import VideoFileClip

from app.utils.constants import COMPRESSED_VIDS_TEMP_FOLDER, S3_HLS_FOLDER, TEMP_FOLDER, HLS_TEMP_FOLDER, SUBTITLES_TEMP_FOLDER
from app.utils.gcs import delete_blob_from_gcs, download_file_from_gcs
from app.utils.video.compress_video import compress_video
from app.utils.video.generate_hls import generate_hls
from app.utils.video.delete_video import delete_video
from app.utils.video.store_video_metadata import store_video_metadata
from app.utils.s3 import upload_file_to_s3, delete_s3_folder_contents
from app.core.logging import logger
from app.services.email import send_email

COMPRESSED_VIDS_TEMP_FOLDER.mkdir(parents=True, exist_ok=True)
HLS_TEMP_FOLDER.mkdir(parents=True, exist_ok=True)
SUBTITLES_TEMP_FOLDER.mkdir(parents=True, exist_ok=True)

def process(
    payload: dict,
):
    """ Compress, generate HLS and upload to S3. """
    
    try:
        
        video_id = payload["video_id"]
        video_public_url = payload["temp_video_url"]
        # video_gsutil_uri = convert_gcs_public_url_to_gsutil_uri(video_public_url)
        
        logger.info(f"Downloading video from GCS URL: {video_public_url}")

        local_video_path = download_file_from_gcs(
            video_public_url,
            os.path.join(TEMP_FOLDER, "videos", f"{video_id}.mp4")
        )
        if os.path.exists(local_video_path):
            logger.info(f"Local video file saved to: {local_video_path}")

        compressed_video_path = compress_video(local_video_path)
        hls_output = generate_hls(video_id, compressed_video_path)
        
        # ** Upload HLS to S3
        hls_url = upload_file_to_s3(
            hls_output, 
            S3_HLS_FOLDER, 
            f"{video_id}/playlist.m3u8", 
            video_id
        )

        # ** Transcribe video
        # local_subtitle_path = transcribe_video(video_id, video_gsutil_uri)        
        # with open(local_subtitle_path, "rb") as subtitle_file:
        #     public_subtitle_url = upload_file_to_gcs(
        #         subtitle_file,
        #         GCS_SUBTITLES_FOLDER,
        #         f"{video_id}.srt",
        #         settings.GCS_PERMANENT_FILES_BUCKET
        #     )

        # logger.info(f"Subtitles uploaded to {public_subtitle_url}")
        
        video_clip = VideoFileClip(compressed_video_path)
        duration = int(video_clip.duration)
        
        # ** Define Variants (Resolutions & Bitrates)
        variants = [
            ("1080p", 5000, f"hls/{video_id}/1080p/playlist.m3u8"),
            ("720p", 3000, f"hls/{video_id}/720p/playlist.m3u8"),
            ("480p", 1500, f"hls/{video_id}/480p/playlist.m3u8"),
            ("360p", 800, f"hls/{video_id}/360p/playlist.m3u8"),
        ]

        store_video_metadata(
            video_id, 
            hls_url, 
            duration, 
            variants,
            # public_subtitle_url
        )
        
    except FileNotFoundError as e:
        logger.error(f"Video file not found: {str(e)}", exc_info=True)

    except Exception as e:
        logger.error(f"Video processing failed: {str(e)}", exc_info=True)
        delete_s3_folder_contents(url_or_prefix=f"hls/{video_id}")
        # delete_blob_from_gcs(public_subtitle_url)
        delete_video(video_id)
        send_email(
            to_email="wonderspacedapp@gmail.com",
            subject="Video Processing Failed",
            body_html=f"<p>Hi Edna,</p><p>Video with ID {video_id} failed to process. You can reach out to the dev team for assistance.</p><p>Best regards,</p><p>Wonderspaced Dev Team</p>",
        )
        raise
         
    finally:
        # Clean up local files
        if local_video_path and os.path.exists(local_video_path):
            os.remove(local_video_path)
        if compressed_video_path and os.path.exists(compressed_video_path):
            os.remove(compressed_video_path)
        if hls_output and os.path.exists(hls_output):
            shutil.rmtree(hls_output)
        if video_public_url:
            delete_blob_from_gcs(video_public_url)
        # if local_subtitle_path and os.path.exists(local_subtitle_path):
        #     os.remove(local_subtitle_path)