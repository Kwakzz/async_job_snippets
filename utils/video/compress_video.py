from pathlib import Path
import ffmpeg
from app.core.logging import logger
from app.utils.constants import COMPRESSED_VIDS_TEMP_FOLDER


def compress_video(video_path: str) -> str:
    """Compress video using FFmpeg (libx264, 2-pass, CRF 28)."""
    
    try:
        logger.info(f"Compression beginning for video in {video_path}")
        
        compressed_path = f"{COMPRESSED_VIDS_TEMP_FOLDER}/{Path(video_path).stem}.mp4"
        ffmpeg.input(video_path).output(
            compressed_path, 
            vcodec="libx264", 
            crf=28, 
            preset="veryfast",
            threads=1,
        ).run(overwrite_output=True, capture_stdout=True, capture_stderr=True)
        
        logger.info(f"Video compressed and written to {compressed_path}")
        return compressed_path
    
    except ffmpeg.Error as e:
        err_msg = e.stderr.decode('utf8', errors='ignore') if e.stderr else str(e)
        logger.error(f"An FFmpeg error occurred:\n{err_msg}", exc_info=True)
        raise
    
    except Exception as e:
        logger.error("An error occurred while compressing the video: {}", str(e), exc_info=True)
        raise