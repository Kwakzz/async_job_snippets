import os
from pathlib import Path
import shutil

from app.core.config import settings
from app.core.logging import logger
from app.utils.constants import s3_transfer, s3_client

import mimetypes


def upload_file_to_s3(
    file_path: str, 
    folder_name: str, 
    file_name: str = None, 
    instance_id = None,
):
    """
    Uploads a file or folder to S3 from a temporary path. Returns a single file url if file name is not null, or a list of URLs if otherwise.
    """

    try:
        urls = []
        if os.path.isdir(file_path):
            # Upload each file inside the directory
            for root, _, files in os.walk(file_path):
                for file in files:
                    full_path = os.path.join(root, file)
                    s3_key = f"{folder_name}/{instance_id}/{file}" if instance_id else f"{folder_name}/{file}"
                    s3_transfer.upload_file(
                        full_path,
                        settings.AWS_STORAGE_BUCKET_NAME,
                        s3_key,
                        extra_args={
                            "ContentType": mimetypes.guess_type(file)[0] or "application/octet-stream"
                        }
                    )
                    url = f"https://{settings.AWS_STORAGE_BUCKET_NAME}.s3.{settings.AWS_S3_REGION_NAME}.amazonaws.com/{s3_key}"
                    urls.append(url)
        else:
            # Upload single file
            s3_transfer.upload_file(
                file_path,
                settings.AWS_STORAGE_BUCKET_NAME,
                f"{folder_name}/{file_name}",
                extra_args={"ContentType": mimetypes.guess_type(file_name)[0] or "application/octet-stream"}
            )
        
        if file_name: 
            return f"https://{settings.AWS_STORAGE_BUCKET_NAME}.s3.{settings.AWS_S3_REGION_NAME}.amazonaws.com/{folder_name}/{file_name}"
        else:
            return urls
            
            
    except Exception as e:
        logger.error(f"File upload failed: {str(e)}")
        raise  
    
    finally:
        # ** Cleanup: Remove file/folder after upload
        if os.path.isdir(file_path):
            shutil.rmtree(file_path)  # Delete folder
        else:
            Path(file_path).unlink(missing_ok=True)  # Delete file
            

def delete_s3_folder_contents(
    url_or_prefix: str, 
    bucket: str = settings.AWS_STORAGE_BUCKET_NAME
) -> None:
    """
    Delete all objects under a given S3 prefix. The prefix is extracted from a full URL or provided directly.
    """
    try:
        prefix = url_or_prefix
        if ".amazonaws.com/" in url_or_prefix:
            prefix = url_or_prefix.split(".amazonaws.com/")[1]
            prefix = "/".join(prefix.split("/")[:-1]) + "/"

        logger.info(f"Deleting all S3 files under prefix: {prefix}")

        response = s3_client.list_objects_v2(Bucket=bucket, Prefix=prefix)
        if "Contents" in response:
            keys = [{"Key": obj["Key"]} for obj in response["Contents"]]
            s3_client.delete_objects(Bucket=bucket, Delete={"Objects": keys})
            for obj in keys:
                logger.info(f"Deleted from S3: {obj['Key']}")
                
    except Exception as e:
        logger.error(f"Error deleting files from S3: {str(e)}")
        raise