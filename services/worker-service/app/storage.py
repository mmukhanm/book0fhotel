import os
from functools import lru_cache

import boto3


@lru_cache
def client():
    return boto3.client(
        "s3",
        endpoint_url=os.getenv("S3_ENDPOINT", "https://storage.yandexcloud.net"),
        region_name="ru-central1",
        aws_access_key_id=os.environ["S3_ACCESS_KEY"],
        aws_secret_access_key=os.environ["S3_SECRET_KEY"],
    )


def put_text(bucket: str, key: str, body: str) -> None:
    client().put_object(
        Bucket=bucket, Key=key, Body=body.encode(), ContentType="text/plain; charset=utf-8"
    )
