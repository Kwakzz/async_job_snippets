import math
import ffmpeg
from app.utils.constants import HLS_TEMP_FOLDER
from app.core.logging import logger
import os


def generate_hls(video_id: str, video_path: str) -> str:
    """
    Generate HLS playlist & segments with re-encoding for better compatibility.

    Args:
        video_id: A unique identifier for the video.
        video_path: The path to the source video file.

    Returns:
        The path to the directory containing the HLS playlist and segments.

    Raises:
        FileNotFoundError: If the source video_path does not exist.
        ffmpeg.Error: If ffmpeg encounters an error during processing.
        Exception: For other unexpected errors.
    """
    # --- Configuration ---
    hls_segment_time_seconds = 6  # Target segment duration (e.g., 6 seconds)
    keyframe_interval_seconds = 2 # Target keyframe interval (e.g., every 2 seconds)
    video_codec = "libx264"
    video_profile = "main"       # Or "baseline" for even wider compatibility, "high" for better quality/compression, "main" for better compatibility
    video_level = "3.1"          # Common level, adjust if needed (e.g., 4.0)
    video_preset = "superfast"        # Encoding speed vs. compression (ultrafast, superfast, veryfast, faster, fast, medium, slow, slower, veryslow)
    video_pixel_format = "yuv420p" # Standard pixel format
    audio_codec = "aac"
    audio_bitrate = "128k"
    audio_channels = 2           # Assuming stereo
    # ---------------------

    # Validate source path
    if not os.path.exists(video_path):
        logger.error(f"Source video file not found: {video_path}")
        raise FileNotFoundError(f"Source video file not found: {video_path}")

    # Define output paths
    hls_path = os.path.join(HLS_TEMP_FOLDER, video_id)
    playlist_path = os.path.join(hls_path, "playlist.m3u8")

    try:
        logger.info(f"Starting HLS generation (with re-encoding) for video ID: {video_id}")
        logger.info(f"Source: {video_path}")
        logger.info(f"Output HLS path: {hls_path}")

        # Ensure output directory exists
        os.makedirs(hls_path, exist_ok=True)

        # --- Probe video for frame rate ---
        logger.info("Probing video for metadata...")
        try:
            probe = ffmpeg.probe(video_path)
            video_info = next((stream for stream in probe['streams'] if stream['codec_type'] == 'video'), None)
            if not video_info:
                raise ValueError("No video stream found in the input file.")

            frame_rate_str = video_info.get('avg_frame_rate', '30/1') # Use avg_frame_rate
            # Calculate frame rate as a float
            num_str, den_str = frame_rate_str.split('/')
            num, den = int(num_str), int(den_str)
            frame_rate = num / den if den != 0 else 30.0 # Default to 30 if calculation fails
            logger.info(f"Detected frame rate: {frame_rate:.2f} fps")

        except (ffmpeg.Error, ValueError, IndexError, TypeError) as probe_err:
            logger.warning(f"Could not accurately probe frame rate: {probe_err}. Defaulting to 30 fps for GOP calculation.")
            frame_rate = 30.0 # Default frame rate

        # Calculate GOP size (Group of Pictures) based on keyframe interval
        # GOP size = frame rate * keyframe interval
        gop_size = math.ceil(frame_rate * keyframe_interval_seconds)
        logger.info(f"Calculated GOP size (keyframe interval): {gop_size}")
        # --- End Probe ---


        # --- Build ffmpeg command ---
        logger.info("Configuring ffmpeg command...")
        input_stream = ffmpeg.input(video_path)

        # Prepare output arguments
        output_args = {
            # Video options
            "vcodec": video_codec,
            "profile:v": video_profile, # Note: Use profile:v for libx264
            "level": video_level,
            "pix_fmt": video_pixel_format,
            "preset": video_preset,
            "g": gop_size,              # Keyframe interval (GOP size)
            "keyint_min": gop_size,     # Minimum keyframe interval
            "sc_threshold": 0,          # Disable scene change detection for strict GOP

            # Audio options
            "acodec": audio_codec,
            "ab": audio_bitrate,
            "ac": audio_channels,

            # HLS options
            "format": "hls",
            "hls_time": hls_segment_time_seconds,
            "hls_playlist_type": "vod",
            "hls_segment_filename": os.path.join(hls_path, "segment%03d.ts"), # Naming pattern for segments
            # "hls_flags": "delete_segments", # Uncomment if you want ffmpeg to delete segments after processing (usually not desired for VOD)
            
            # "force_key_frames": f"expr:gte(t,n_forced*{hls_segment_time_seconds})",


            # Other options
            "threads": 0                # Use multiple threads (0 = auto)
        }

        # Create the output stream
        stream = ffmpeg.output(input_stream, playlist_path, **output_args)

        # --- End Build ffmpeg command ---

        # --- Execute ffmpeg ---
        logger.info("Running ffmpeg command...")
        # Use run_async for potentially better handling or run() for simplicity
        # For debugging, capture stdout/stderr
        process = ffmpeg.run_async(stream, pipe_stdout=True, pipe_stderr=True, overwrite_output=True)
        out, err = process.communicate() # Wait for completion

        if process.returncode != 0:
            # Decode stderr for logging
            stderr_output = err.decode('utf-8', errors='ignore')
            logger.error(f"ffmpeg failed with return code {process.returncode}")
            logger.error(f"ffmpeg stderr:\n{stderr_output}")
            raise ffmpeg.Error(cmd=process.args, stdout=out, stderr=err) # Pass original bytes to Error

        stdout_output = out.decode('utf-8', errors='ignore')
        logger.info(f"ffmpeg completed successfully.")
        # Uncomment below if you want to see ffmpeg's stdout
        # logger.debug(f"ffmpeg stdout:\n{stdout_output}")
        # --- End Execute ffmpeg ---

        logger.info(f"HLS playlist and segments generated successfully in: {hls_path}")
        return hls_path

    except ffmpeg.Error as e:
        # Ensure stderr is logged even if already captured above
        stderr_output = e.stderr.decode('utf-8', errors='ignore') if e.stderr else 'No stderr output available'
        logger.error(f"ffmpeg error during HLS generation for {video_id}: {str(e)}\nffmpeg stderr:\n{stderr_output}", exc_info=False) # exc_info=False as we log stderr manually
        raise # Re-raise the specific ffmpeg.Error

    except Exception as e:
        logger.error(f"Error during HLS generation for {video_id}: {str(e)}", exc_info=True)
        raise # Re-raise the caught exception