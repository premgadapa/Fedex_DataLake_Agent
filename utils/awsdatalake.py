
from datalakeutils import DatalakeStorage
import boto3
from pathlib import Path
import os
from typing import Any
from dotenv import load_dotenv
load_dotenv()

class AWSDataLake(DatalakeStorage):

    def __init__(self, aws_access_key: str, aws_secret_key: str, region: str):
        self.aws_access_key = aws_access_key
        self.aws_secret_key = aws_secret_key
        self.region = region

        # Create an S3 client using the provided AWS credentials and region
        self.s3_client = boto3.client(
            "s3",
            aws_access_key_id=self.aws_access_key,
            aws_secret_access_key=self.aws_secret_key,
            region_name=self.region
        )
        # Path location of teh root directory
        self.root_path = Path(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

    #######################################
    # Internal Helper Functions
    #######################################

    @staticmethod # Because we are not using any instance of the class in this method
    def _normalize_key(path: str) -> str:

        """
        Standardize an S3 object key before sending it to AWS.
        S3 does not use traditional file-system paths. Objects are identified 
        by keys, so this method removes surrounding whitespace and leading slashes
        and rejects unsafe parent-directory segments.

        For example:

            User input                  Normalized key
            /raw/sales.csv              raw/sales.csv
            raw/sales.csv               raw/sales.csv
            ///raw/sales.csv            raw/sales.csv
            "   "                       ValueError
            raw/../secret.csv           ValueError
        
        """
        if not isinstance(path, str) or not path.strip():
            raise ValueError("The path must be a non-empty string.")
        
        key = path.lstrip("/")

        if not key:
            raise ValueError("The key path can't be empty")

        if ".." in key:
            raise ValueError("The key path can't contain '..' to prevent directory traversal.")

        return key
    
    @staticmethod
    def _normalize_prefix(path: str) -> str:

        """
        Standardize an S3 object prefix before listing objects.

        Prefixes are key patterns rather than physical directories. 
        This method removes surrounding whitespace and slashes, adds the trailing
        slash for non-empty prefixes, and rejects unsafe parent-directory segments.

        For example:

            User input                  Normalized key
            /raw/sales                  raw/sales.csv
            raw/sales                   raw/sales.csv
            "   "                       ValueError
            raw/../secret               ValueError
        
        """
        if not isinstance(path, str):
            raise ValueError("The directory path must be a non-empty string.")
        
        path = path.strip().strip("/")

        if ".." in path.split("/"):
            raise ValueError("The key path can't contain '..' to prevent directory traversal.")

        return f"{path}/" if path else ""

    def _file_exists(self, bucket: str, path: str) -> bool:
        """Check whether an object key exists in an S3 object.

        This performs an S3 ``HeadObject`` request after normalizing the 
        provided key. A missing object returns ``False``; other AWS errors
        are passed through.

        """
        try:
            self.s3_client.head_object(Bucket=bucket, Key=self._normalize_key(path))
            return True
        except self.s3_client.exceptions.ClientError as e:
            if e.response['Error']['Code'] == '404':
                return False
            raise
        
    def _ensure_destination_available(
            self,
            bucket: str,
            path: str,
            overwrite: bool) -> None:
        """Protect an existing S3 object from accidental overwrites.

        when overwrite protection is enabled, the destination key is checked
        before upload or copy. If an object already exists, the operation 
        stops and raises FileExistsError instaed of replacing it.

        """

        if not overwrite and self.file_exists(bucket, path):
            raise FileExistsError(
                f"s3://{bucket}/{path} file already exists."
            )

    ########################################
    # Main AWS Data Lake Operations
    ########################################

    def upload_file(self, local_path: str, bucket: str, destination_path: str, overwrite: bool = False) -> None:
        
        # resolve teh full local path by combining the root path with the provided relative path 
        source = self.root_path / local_path

        if not source.is_file():
            raise FileNotFoundError(f"The local file '{source}' does not exist.")
        
        destination_path = self._normalize_key(destination_path)
        self._ensure_destination_available(bucket, destination_path, overwrite)

        # Uploading the local file to the specified S3 destination
        try:
            self.s3_client.upload_file(
                Filename=str(source),
                Bucket=bucket,
                Key=destination_path
            )

        except self.s3_client.exceptions.ClientError as e:
            raise RuntimeError(f"Failed to upload '{source}' to 's3://{bucket}/{destination_path}'")

    def download_file(self, bucket: str, source_path: str, local_path: str) -> None:
        pass

    def copy_file(
        self, source_bucket: str, source_path: str,
        destination_bucket: str, destination_path: str,
        overwrite: bool = False) -> None:
        pass

    def move_file(
        self, source_bucket: str, source_path: str,
        destination_bucket: str, destination_path: str,
        overwrite: bool = False) -> None:
        pass

    def delete_file(self, bucket: str, path: str) -> None:
        pass

    def list_files(
        self, bucket: str, path: str = "",
        recursive: bool = True) -> list[dict[str, Any]] :
        pass

    def create_directory(self, bucket: str, path: str) -> None:
        pass

    def get_file_metadata(
        self, bucket: str, path: str) -> dict[str, Any]:
        pass

    def file_exists(
        self, bucket: str, path: str) -> bool: 
        pass

    def create_bucket(self, name: str) -> None:
        pass

    def list_buckets(self) -> list[str]:
        pass

    def printme(self):
        print("AwsDataLake instance with root path: ", self.root_path)
        print("S3 client configured: ", self.s3_client is not None)

if __name__ == "__main__":

    aws_access_key = os.getenv("AWS_ACCESS_KEY")
    aws_secret_key = os.getenv("AWS_SECRET_KEY")
    region_name = os.getenv("AWS_REGION")
    
    obj = AWSDataLake(
        aws_access_key=aws_access_key,
        aws_secret_key=aws_secret_key,
        region=region_name)
    
    obj.printme()
    obj.upload_file(
        local_path = "data/customer.csv",
        bucket = "datalakeagentbucket",
        destination_path = "customers.csv",
        overwrite = True 
    )