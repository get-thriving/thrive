"""Tests for the image store properties."""

from pathlib import Path

import pytest
from jupiter.core.backend_blend import JupiterWebApiImageStore
from jupiter.core.common.sub.images.sub.image.image_purpose import ImagePurpose
from jupiter.core.common.sub.images.sub.image.image_store_properties import (
    ImageStoreProperties,
)

_VARS = [
    "WEBAPI_IMAGE_STORE",
    "IMAGE_STORE_LOCAL_ROOT",
    "IMAGE_STORE_GCS_CREDENTIALS",
    "IMAGE_STORE_GCS_AVATARS_BUCKET",
    "IMAGE_STORE_GCS_AVATARS_PUBLIC_BASE_URL",
]


@pytest.fixture(autouse=True)
def _clean_env(monkeypatch: pytest.MonkeyPatch) -> None:
    for var in _VARS:
        monkeypatch.delenv(var, raising=False)


def test_defaults_to_a_local_store(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.chdir(tmp_path)
    properties = ImageStoreProperties.from_env()
    assert properties.backend == JupiterWebApiImageStore.LOCAL
    assert properties.local_root == (tmp_path / "images").resolve()
    assert properties.gcs_buckets == {}


def test_local_root_can_be_set(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv("WEBAPI_IMAGE_STORE", "local")
    monkeypatch.setenv("IMAGE_STORE_LOCAL_ROOT", str(tmp_path / "somewhere"))
    properties = ImageStoreProperties.from_env()
    assert properties.local_root == (tmp_path / "somewhere").resolve()


def test_gcs_needs_credentials(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("WEBAPI_IMAGE_STORE", "gcs")
    monkeypatch.setenv("IMAGE_STORE_GCS_AVATARS_BUCKET", "a-bucket")
    with pytest.raises(Exception, match="IMAGE_STORE_GCS_CREDENTIALS"):
        ImageStoreProperties.from_env()


def test_gcs_needs_a_bucket_per_purpose(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("WEBAPI_IMAGE_STORE", "gcs")
    monkeypatch.setenv("IMAGE_STORE_GCS_CREDENTIALS", "{}")
    with pytest.raises(Exception, match="IMAGE_STORE_GCS_AVATARS_BUCKET"):
        ImageStoreProperties.from_env()


def test_gcs_settings(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("WEBAPI_IMAGE_STORE", "gcs")
    monkeypatch.setenv("IMAGE_STORE_GCS_CREDENTIALS", '{"type": "service_account"}')
    monkeypatch.setenv(
        "IMAGE_STORE_GCS_AVATARS_BUCKET", "jupiter-thrive-staging-avatars"
    )
    properties = ImageStoreProperties.from_env()
    assert properties.backend == JupiterWebApiImageStore.GCS
    assert properties.gcs_credentials == {"type": "service_account"}
    bucket = properties.gcs_buckets[ImagePurpose.AVATARS]
    assert bucket.name == "jupiter-thrive-staging-avatars"
    assert bucket.public_base_url == ""


@pytest.mark.parametrize(
    "credentials", ["not json", "[1, 2]", '"a string"', '{"private_key": 12}']
)
def test_gcs_credentials_must_be_a_json_object(
    monkeypatch: pytest.MonkeyPatch, credentials: str
) -> None:
    monkeypatch.setenv("WEBAPI_IMAGE_STORE", "gcs")
    monkeypatch.setenv("IMAGE_STORE_GCS_CREDENTIALS", credentials)
    monkeypatch.setenv(
        "IMAGE_STORE_GCS_AVATARS_BUCKET", "jupiter-thrive-staging-avatars"
    )
    with pytest.raises(Exception, match="not valid service account JSON"):
        ImageStoreProperties.from_env()


def test_credentials_stay_out_of_the_repr(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("WEBAPI_IMAGE_STORE", "gcs")
    monkeypatch.setenv(
        "IMAGE_STORE_GCS_CREDENTIALS", '{"private_key": "super-secret-key-material"}'
    )
    monkeypatch.setenv(
        "IMAGE_STORE_GCS_AVATARS_BUCKET", "jupiter-thrive-staging-avatars"
    )
    assert "super-secret-key-material" not in repr(ImageStoreProperties.from_env())


def test_unknown_store_is_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("WEBAPI_IMAGE_STORE", "s3")
    with pytest.raises(ValueError, match="s3"):
        ImageStoreProperties.from_env()
