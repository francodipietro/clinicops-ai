"""HTTP-only client used by the temporary Streamlit interface."""

import os

import httpx


class APIUnavailable(Exception):
    """A safe error for the dashboard when its API cannot provide data."""

    def __init__(self, code: str = "api_unavailable"):
        self.code = code
        super().__init__(code)


def request(method: str, path: str, **kwargs):
    base = os.environ.get("CLINICOPS_API_URL", "http://127.0.0.1:8000/api/v1").rstrip("/")
    try:
        response = httpx.request(method, base + path, timeout=60, **kwargs)
        if response.status_code >= 400:
            try:
                code = response.json().get("error", {}).get("code", "api_unavailable")
            except ValueError:
                code = "api_unavailable"
            raise APIUnavailable(code)
        return response.json()
    except (httpx.HTTPError, ValueError) as exc:
        raise APIUnavailable() from exc


def canonical_specialties(values):
    """Convert widget values in either supported language to stable API identifiers."""
    from clinicops.i18n import TEXT

    lookup = {}
    for translations in TEXT.values():
        for canonical, label in translations["specialty_names"].items():
            lookup[canonical] = canonical
            lookup[label] = canonical
    try:
        return tuple(lookup[value] for value in values)
    except KeyError as exc:
        raise ValueError("Unknown specialty selection") from exc


def specialty_query(values):
    """Build API query parameters using canonical identifiers only."""
    return [("specialty", value) for value in canonical_specialties(values)]


def user_error_key(error: APIUnavailable):
    """Map known API failures to accurate localized messages."""
    return {
        "dataset_limit_reached": "dataset_limit",
        "invalid_specialty": "invalid_specialty",
        "invalid_date_range": "invalid_date_range",
        "invalid_request": "invalid_request",
        "insufficient_history": "insufficient_history",
        "dataset_not_found": "dataset_not_found",
    }.get(error.code, "api_error")
