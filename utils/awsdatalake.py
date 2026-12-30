
from datalakeutils import DatalakeStorage
import boto3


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
    
        

    