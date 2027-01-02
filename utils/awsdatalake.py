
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
        
        # Resolve teh full local path by combining the root path with the provided relative local path 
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
        
        source_path = self._normalize_key(source_path)

        # Resolve teh full local path by combining the root path with the provided relative local path
        local_path = self.root_path / local_path

        try:
            self.s3_client.download_file(
                Bucket=bucket,
                Key=source_path,
                Filename=str(local_path)
            )
            return f"Downloaded 's3://{bucket}/{source_path}' to '{local_path}' successfully."
        
        except self.s3_client.exceptions.ClientError as e:
            raise RuntimeError(f"Failed to download 's3://{bucket}/{source_path}' to '{local_path}': {e}")


    def copy_file(self, source_bucket: str, source_path: str,
                  destination_bucket: str, destination_path: str, overwrite: bool = False) -> None:
        
        source_path = self._normalize_key(source_path)
        destination_path = self._normalize_key(destination_path)
        self._ensure_destination_available(destination_bucket, destination_path, overwrite)

        try:
            copy_source = {
                'Bucket': source_bucket,
                'Key': source_path
            }
            self.s3_client.copy(
                CopySource=copy_source,
                Bucket=destination_bucket,
                Key=destination_path
            )
            return f"File copied successfully to s3://{destination_bucket}/{destination_path}"

        except Exception as e:
            return f"Failed to copy file to s3//{destination_bucket}/{destination_path}. Error: {e}"


    def move_file(self, source_bucket: str, source_path: str, 
                  destination_bucket: str, destination_path: str, overwrite: bool = False) -> None:
        
        source_path = self._normalize_key(source_path)
        destination_path = self._normalize_key(destination_path)
        self._ensure_destination_available(destination_bucket, destination_path, overwrite)

        try:
            copy_source ={
                'Bucket': source_bucket,
                'Key': source_path
            }
            self.s3_client.copy(
                CopySource=copy_source,
                Bucket=destination_bucket,
                Key=destination_path
            )
            self.s3_client.delete_object(
                Bucket=source_bucket,
                Key=source_path
            )
            return f"File moved successfully to s3://{destination_bucket}/{destination_path}"
        except Exception as e:
            return f"Failed to move file to s3://{destination_bucket}/{destination_path}. Error: {e}"

        
    def delete_file(self, bucket: str, path: str) -> None:
        path = self._normalize_key(path)
        try:
            self.s3_client.delete_object(
                Bucket=bucket, 
                Key=path
                )
            return f"File 's3://{bucket}/{path}' deleted successfully."
        except Exception as e:
            return f"Failed to delete file 's3://{bucket}/{path}'. Error: {e}"


    def list_files(self, bucket: str, path: str = "", 
                   recursive: bool = True) -> list[dict[str, Any]] :
        
        # Normalize the path to ensure it is is in the correct format for s3 operations.
        path = self._normalize_key(path)
        try:
            paginator = self.s3_client.get_paginator('list_objects_v2')
            result = []
            for page in paginator.paginate(Bucket=bucket, Prefix=path):
                for obj in page.get('Contents', []):
                    result.append(obj)
            return result
        except Exception as e:
            return f"Falied to list the files in s3://{bucket}/{path}. Error {e}"
         

    def create_directory(self, bucket: str, path: str) -> None:
        
        # Adding a trailing slash to the path to ensure it is treated as a directory in S3.
        path = path.rstrip('/') + '/'

        path = self._normalize_key(path)
        try:
            self.s3_client.put_object(
                Bucket=bucket,
                Key=path
            )
            return f"Directory created successfully at s3://{bucket}/{path}"
        except Exception as e:
            return f"Failed to create Directory at s3://{bucket}/{path}. Error: {e}"
        

    def get_file_metadata(self, bucket: str, path: str) -> dict[str, Any]:

        path = self._normalize_key(path)
        try:
            response = self.s3_client.head_object(
                Bucket=bucket,
                Key=path
            )
            return response
        except Exception as e:
            return f"Failed to get metadata for s3://{bucket}/{path}. Error as {e}"

    def file_exists(self, bucket: str, path: str) -> bool: 
        return self._file_exists(bucket, path)

    def create_bucket(self, name: str) -> None:
        try:
            self.s3_client.create_bucket(Bucket=name)
            return f"Bucket '{name}' created successfully."
        except Exception as e:
            return f"Failed to create the bucket '{name}'. Error: {e}"

    def list_buckets(self) -> list[str]:
        try:
            response = self.s3_client.list_buckets()
            return [bucket['Name'] for bucket in response.get('Buckets', [])]
        except Exception as e:
            return f"Failed to list buckets. Error: {e}"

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

    # Upload File Example
    # obj.upload_file(
    #     local_path = "data/customer.csv",
    #     bucket = "datalakeagentbucket",
    #     destination_path = "customers.csv",
    #     overwrite = True 
    # )

    # Download Fle Example
    # obj.download_file(
    #     bucket="datalakeagentbucket",
    #     source_path="customers.csv", 
    #     local_path="data/downloads/customers.csv"
    # )

    # Create Directory Example
    # obj.create_directory(
    #     bucket="datalakeagentbucket",
    #     path="new_directory/"
    # )

    # Copy File example
    # obj.copy_file(
    #     source_bucket="datalakeagentbucket",
    #     source_path="customers.csv",
    #     destination_bucket="datalakeagentbucket",
    #     destination_path="new_directory/customers_copy.csv"
    # )

    # Create Directory Example
    # obj.create_directory(
    #     bucket="datalakeagentbucket",
    #     path="another_directory/"
    #     )

    # # Moving File Example
    # obj.move_file(
    #     source_bucket="datalakeagentbucket",
    #     source_path="new_directory/customers_copy.csv",
    #     destination_bucket="datalakeagentbucket",
    #     destination_path="another_directory/customers.csv"
    # )

    # List Files Example
    result = obj.list_files(bucket="datalakeagentbucket", path="another_directory/")
    print("Files in another_directory/': ", result)