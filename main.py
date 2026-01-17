import sys
import os
from app.core.logging import logger
from app.utils.video.process_video import process

def main():
    try:
        # Get arguments passed to the container from sys.argv
        if len(sys.argv) < 5:
            raise ValueError("Missing required arguments: --video_id and --temp_video_url")
            
        # Parse arguments passed to the container
        # Note: You must match the order and names from your run_job call
        video_id = sys.argv[sys.argv.index("--video_id") + 1]
        temp_video_url = sys.argv[sys.argv.index("--temp_video_url") + 1]

        logger.info(f"Starting video processing for video_id: {video_id}")
        
        process({
            "video_id": video_id,
            "temp_video_url": temp_video_url
        })
        
        logger.info(f"Processed video: {video_id}")
        
        return 0
        
    except ValueError as e:
        logger.error(f"Validation error: {str(e)}", exc_info=True)
        sys.exit(1)
        
    except Exception as e:
        logger.error(f"Error processing video: {str(e)}", exc_info=True)
        sys.exit(1)

if __name__ == "__main__":
    main()