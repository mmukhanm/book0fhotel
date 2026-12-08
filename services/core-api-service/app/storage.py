import os
from functools import lru_cache

import boto3
from botocore.config import Config


def _make(endpoint: str):
    return boto3.client(
        "s3",
        endpoint_url=endpoint,
        region_name="ru-central1",
        aws_access_key_id=os.environ["S3_ACCESS_KEY"],
        aws_secret_access_key=os.environ["S3_SECRET_KEY"],
        config=Config(signature_version="s3v4"),
    )


def _endpoint() -> str:
    return os.getenv("S3_ENDPOINT", "https://storage.yandexcloud.net")


@lru_cache
def client():
    return _make(_endpoint())


@lru_cache
def signer():
    # Links are opened by the browser; locally it reaches the emulator under another name.
    return _make(os.getenv("S3_PUBLIC_ENDPOINT") or _endpoint())


def put_json(bucket: str, key: str, body: str) -> None:
    client().put_object(Bucket=bucket, Key=key, Body=body.encode(), ContentType="application/json")


def presigned(method: str, bucket: str, key: str, seconds: int = 600) -> str:
    return signer().generate_presigned_url(
        method, Params={"Bucket": bucket, "Key": key}, ExpiresIn=seconds
    )
