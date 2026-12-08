import os
from functools import lru_cache

import boto3
from botocore.config import Config


@lru_cache
def client():
    return boto3.client(
        "s3",
        endpoint_url=os.getenv("S3_ENDPOINT", "https://storage.yandexcloud.net"),
        region_name="ru-central1",
        aws_access_key_id=os.environ["S3_ACCESS_KEY"],
        aws_secret_access_key=os.environ["S3_SECRET_KEY"],
        config=Config(signature_version="s3v4"),
    )


def put_json(bucket: str, key: str, body: str) -> None:
    client().put_object(Bucket=bucket, Key=key, Body=body.encode(), ContentType="application/json")


def presigned(method: str, bucket: str, key: str, seconds: int = 600) -> str:
    return client().generate_presigned_url(
        method, Params={"Bucket": bucket, "Key": key}, ExpiresIn=seconds
    )
