"""
URL security helpers for HTTPS requirement checks.

Provides redirect-aware URL evaluation utilities for checks that require
encrypted channel validation.
"""

from __future__ import annotations

from typing import Any

import requests


def probe_http_upgrade(url: str, timeout: int = 5) -> dict[str, Any]:
    """Probe an HTTP URI, follow redirects, and classify as encrypted or insecure.

    Inputs:
        - url: HTTP URI to probe
        - timeout: Request timeout in seconds
    Outputs:
        - Dictionary with secure flag, reason_code, original_url, and final_url
    """
    methods = ("head", "get")
    for method in methods:
        try:
            if method == "head":
                response = requests.head(
                    url,
                    allow_redirects=True,
                    timeout=timeout,
                )
            else:
                response = requests.get(
                    url,
                    allow_redirects=True,
                    timeout=timeout,
                    stream=True,
                )

            final_url = (response.url or "").strip()
            final_lower = final_url.lower()
            response.close()

            if final_lower.startswith("https://"):
                return {
                    "secure": True,
                    "reason_code": "redirected_to_https",
                    "original_url": url,
                    "final_url": final_url,
                }

            if final_lower.startswith("http://"):
                return {
                    "secure": False,
                    "reason_code": "resolved_to_http",
                    "original_url": url,
                    "final_url": final_url,
                }

            return {
                "secure": False,
                "reason_code": "resolved_non_https",
                "original_url": url,
                "final_url": final_url,
            }
        except requests.RequestException:
            continue

    return {
        "secure": False,
        "reason_code": "redirect_probe_failed",
        "original_url": url,
        "final_url": None,
    }


def evaluate_encrypted_uri(
    url: str,
    timeout: int = 5,
) -> dict[str, Any]:
    """Evaluate whether a URI is effectively encrypted, with redirect awareness.

    Inputs:
        - url: URI to evaluate for encrypted transport
        - timeout: Request timeout in seconds for redirect probing
    Outputs:
        - Dictionary with secure flag, reason_code, original_url, and final_url
    """
    original = (url or "").strip()
    normalized = original.lower()

    if not original:
        return {
            "secure": True,
            "reason_code": "empty_uri",
            "original_url": original,
            "final_url": None,
        }

    if normalized.startswith("https://"):
        http_variant = "http://" + original[len("https://") :]
        http_probe = probe_http_upgrade(http_variant, timeout=timeout)
        if http_probe["secure"]:
            return {
                "secure": True,
                "reason_code": "https_with_http_redirect",
                "original_url": original,
                "final_url": http_probe["final_url"],
            }
        # HTTPS-only endpoints can still comply when the HTTP variant is not served
        # at all, but a reachable HTTP endpoint that stays on plain HTTP is not
        # exclusively encrypted delivery.
        if http_probe["reason_code"] == "redirect_probe_failed":
            return {
                "secure": True,
                "reason_code": "direct_https",
                "original_url": original,
                "final_url": original,
            }
        return {
            "secure": False,
            "reason_code": "https_without_http_redirect",
            "original_url": original,
            "final_url": http_probe["final_url"],
        }

    if normalized.startswith("ssh://"):
        return {
            "secure": True,
            "reason_code": "encrypted_non_http_scheme",
            "original_url": original,
            "final_url": original,
        }

    # SCP-style SSH URIs (e.g. git@github.com:owner/repo.git)
    if "@" in original and ":" in original.split("@", 1)[1]:
        return {
            "secure": True,
            "reason_code": "encrypted_non_http_scheme",
            "original_url": original,
            "final_url": original,
        }

    if not normalized.startswith("http://"):
        return {
            "secure": False,
            "reason_code": "non_encrypted_non_http_scheme",
            "original_url": original,
            "final_url": original,
        }

    # For plain HTTP URLs, probe redirects to see if endpoint forces HTTPS.
    return probe_http_upgrade(original, timeout=timeout)
