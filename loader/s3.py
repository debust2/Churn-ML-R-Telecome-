import io
import os
import time
import pandas as pd

def read_objects(folder):
    import boto3
    from botocore.exceptions import EndpointConnectionError
    s3 = boto3.client("s3", endpoint_url=os.environ["S3_ENDPOINT"],
                      aws_access_key_id=os.environ["MINIO_ROOT_USER"],
                      aws_secret_access_key=os.environ["MINIO_ROOT_PASSWORD"], region_name="us-east-1")
    bucket = "churn-landing"
    for attempt in range(45):
        try:
            if bucket not in [b["Name"] for b in s3.list_buckets()["Buckets"]]:
                s3.create_bucket(Bucket=bucket)
            break
        except EndpointConnectionError:
            if attempt == 44:
                raise
            time.sleep(2)
    frames = []
    for name in ["customers", "activity"]:
        key = f"raw/{name}.parquet"
        s3.upload_file(str(folder / f"{name}.parquet"), bucket, key)
        frames.append(pd.read_parquet(io.BytesIO(s3.get_object(Bucket=bucket, Key=key)["Body"].read())))
    return frames

