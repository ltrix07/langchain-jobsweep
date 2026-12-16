import os
from typing import Any

import httpx

DEFAULT_BASE_URL = "https://jobsweep.works"
KEY_URL = "https://jobsweep.works/api/key"
USER_AGENT = "langchain-jobsweep/0.1.0 (+https://github.com/ltrix07/langchain-jobsweep)"
DESCRIPTION_LIMIT = 8000

_JOB_FIELDS = (
    "id", "title", "company", "location_raw", "remote", "employment_type", "salary_raw",
    "salary_year_min", "salary_year_max", "salary_currency", "posted_at", "first_seen_at",
    "status", "apply_url", "platform", "department",
)


class JobSweepError(Exception):
    pass


def resolve_api_key(api_key: str | None) -> str | None:
    return api_key or os.environ.get("JOBSWEEP_API_KEY")


def _headers(api_key: str | None) -> dict[str, str]:
    headers = {"User-Agent": USER_AGENT, "Accept": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    return headers


def _query(params: dict[str, Any] | None) -> dict[str, Any]:
    return {k: v for k, v in (params or {}).items() if v is not None}


def _parse(response: httpx.Response) -> Any:
    if response.status_code == 429:
        raise JobSweepError(
            "JobSweep rate limit reached: without a key 50 requests a day and 10 a minute "
            f"are allowed per IP address. A free API key raises this to 200 a day: {KEY_URL} "
            "(set it as JOBSWEEP_API_KEY). Paid plans: https://jobsweep.works/pricing"
        )
    if response.status_code == 401:
        raise JobSweepError(
            "JobSweep rejected the API key. Check JOBSWEEP_API_KEY, or get a free key at "
            f"{KEY_URL}"
        )
    if response.status_code == 422:
        raise JobSweepError(f"JobSweep rejected the arguments: {response.text}")
    response.raise_for_status()
    return response.json()


def get(
    path: str,
    params: dict[str, Any] | None = None,
    *,
    api_key: str | None = None,
    base_url: str = DEFAULT_BASE_URL,
    transport: httpx.BaseTransport | None = None,
) -> Any:
    with httpx.Client(
        base_url=f"{base_url.rstrip('/')}/api/v1",
        headers=_headers(resolve_api_key(api_key)),
        timeout=30,
        transport=transport,
    ) as http:
        return _parse(http.get(path, params=_query(params)))


async def aget(
    path: str,
    params: dict[str, Any] | None = None,
    *,
    api_key: str | None = None,
    base_url: str = DEFAULT_BASE_URL,
    transport: httpx.AsyncBaseTransport | None = None,
) -> Any:
    async with httpx.AsyncClient(
        base_url=f"{base_url.rstrip('/')}/api/v1",
        headers=_headers(resolve_api_key(api_key)),
        timeout=30,
        transport=transport,
    ) as http:
        return _parse(await http.get(path, params=_query(params)))


def compact_job(job: dict[str, Any]) -> dict[str, Any]:
    return {k: job[k] for k in _JOB_FIELDS if job.get(k) is not None}


def compact_page(page: dict[str, Any]) -> dict[str, Any]:
    result: dict[str, Any] = {"jobs": [compact_job(j) for j in page["items"]]}
    if page["next_cursor"]:
        result["next_cursor"] = page["next_cursor"]
    return result


def compact_job_detail(detail: dict[str, Any]) -> dict[str, Any]:
    description = detail["description_text"] or ""
    result = compact_job(detail["job"])
    result["description"] = description[:DESCRIPTION_LIMIT]
    result["description_truncated"] = len(description) > DESCRIPTION_LIMIT
    result["sources"] = [
        {k: p[k] for k in ("platform", "tenant", "status", "last_seen_at", "closed_at", "apply_url") if p.get(k) is not None}
        for p in detail["postings"]
    ]
    return result
