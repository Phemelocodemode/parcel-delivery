"""Azure Blob Storage. Without a setting it talks to Azurite, Microsoft's free practice version, on this PC.

For the real cloud, set AZURE_STORAGE_ACCOUNT to the account's name and sign in with `az login`: no key is stored anywhere.
"""
import io
import json
import os

import pandas as pd
from azure.core.exceptions import ResourceExistsError, ResourceNotFoundError
from azure.storage.blob import BlobServiceClient

# Azurite's own account and key. They are the same on every computer and printed in Microsoft's manual, so this is not a secret.
AZURITE = ("DefaultEndpointsProtocol=http;AccountName=devstoreaccount1;AccountKey=Eby8vdM02xNOcqFlqUwJPLlmEtlCDXJ1OUzFT50uSRZ6IFsuFq2UVErCz4I6tq/K1SZFPTOtr/KBHBeksoGMGw==;"
           "BlobEndpoint=http://127.0.0.1:10000/devstoreaccount1;")


def service():
    name = os.environ.get("AZURE_STORAGE_ACCOUNT")
    if name:
        from azure.identity import DefaultAzureCredential
        return BlobServiceClient(f"https://{name}.blob.core.windows.net", credential=DefaultAzureCredential())
    return BlobServiceClient.from_connection_string(AZURITE)


def box(name):
    """A container, made if it is not there yet."""
    c = service().get_container_client(name)
    try:
        c.create_container()
    except ResourceExistsError:
        pass
    return c


def put_frame(container, name, df):
    b = io.BytesIO()
    df.to_parquet(b, index=False)
    container.upload_blob(name, b.getvalue(), overwrite=True)


def get_frame(container, name):
    return pd.read_parquet(io.BytesIO(container.download_blob(name).readall()))


def get_json(container, name, default):
    try:
        return json.loads(container.download_blob(name).readall())
    except ResourceNotFoundError:
        return default
