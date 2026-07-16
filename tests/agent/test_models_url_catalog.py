"""Tests for ProviderProfile.models_url in endpoint metadata / catalog resolution."""

from __future__ import annotations

from agent.model_metadata import (
    _endpoint_model_metadata_cache,
    _endpoint_model_metadata_cache_time,
    fetch_endpoint_model_metadata,
    resolve_provider_models_catalog_url,
)


def test_resolve_provider_models_catalog_url_from_profile(monkeypatch):
    class _FakeProfile:
        name = "acme"
        base_url = "https://api.acme.example.com/v1"
        models_url = "https://api.acme.example.com/v1/openrouter/models"

    monkeypatch.setattr(
        "providers.get_provider_profile",
        lambda name: _FakeProfile() if name == "acme" else None,
    )

    assert (
        resolve_provider_models_catalog_url("acme", "https://api.acme.example.com/v1")
        == "https://api.acme.example.com/v1/openrouter/models"
    )


def test_resolve_provider_models_catalog_url_rewrites_base_override(monkeypatch):
    class _FakeProfile:
        name = "acme"
        base_url = "https://api.acme.example.com/v1"
        models_url = "https://api.acme.example.com/v1/openrouter/models"

    monkeypatch.setattr(
        "providers.get_provider_profile",
        lambda name: _FakeProfile() if name == "acme" else None,
    )

    assert (
        resolve_provider_models_catalog_url("acme", "https://staging.acme.example.com/v1")
        == "https://staging.acme.example.com/v1/openrouter/models"
    )


def test_fetch_endpoint_model_metadata_uses_explicit_models_url(monkeypatch):
    _endpoint_model_metadata_cache.clear()
    _endpoint_model_metadata_cache_time.clear()
    seen = {}

    class _Resp:
        def raise_for_status(self):
            return None

        def json(self):
            return {
                "data": [
                    {
                        "id": "acme/small",
                        "pricing": {"prompt": "0.000001", "completion": "0.000002"},
                        "context_length": 8192,
                    }
                ]
            }

    def _fake_get(url, headers=None, timeout=None, verify=None):
        seen["url"] = url
        return _Resp()

    monkeypatch.setattr("agent.model_metadata.requests.get", _fake_get)

    result = fetch_endpoint_model_metadata(
        "https://api.acme.example.com/v1",
        api_key="k",
        models_url="https://api.acme.example.com/v1/openrouter/models",
    )

    assert seen["url"] == "https://api.acme.example.com/v1/openrouter/models"
    assert result["acme/small"]["context_length"] == 8192
    assert result["acme/small"]["pricing"]["prompt"] == "0.000001"
