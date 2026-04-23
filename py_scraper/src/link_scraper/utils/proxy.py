"""HTTP proxy helpers."""

from __future__ import annotations


def resolve_proxy_url(network_config) -> str | None:
    """Return proxy URL when proxy is enabled for a network config."""
    if not getattr(network_config, "proxy_enabled", True):
        return None
    return getattr(network_config, "proxy_url", None) or None
