import httpx
import pytest

JOB = {
    "id": 7, "title": "Backend Engineer", "company": "Acme", "location_raw": "Berlin, Germany",
    "remote": "hybrid", "employment_type": "full_time", "salary_raw": None, "salary_year_min": 90000,
    "salary_year_max": 120000, "salary_currency": "EUR", "posted_at": None,
    "first_seen_at": "2026-12-01T10:00:00Z", "status": "active", "apply_url": "https://acme.example/jobs/7",
    "platform": "greenhouse", "department": None, "locations": [{"city": "Berlin"}], "member_count": 1,
}


@pytest.fixture
def requests():
    return []


@pytest.fixture
def transport(requests):
    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        path = request.url.path
        if path == "/api/v1/jobs":
            return httpx.Response(200, json={"items": [JOB], "next_cursor": "abc", "complete": True})
        if path == "/api/v1/jobs/7":
            return httpx.Response(200, json={
                "job": JOB, "description_text": "x" * 9000, "description_html": "<p>x</p>",
                "postings": [{"platform": "greenhouse", "tenant": "acme", "status": "active",
                              "apply_url": "https://acme.example/jobs/7", "last_seen_at": "2026-12-16T00:00:00Z",
                              "closed_at": None, "changes": []}],
            })
        if path == "/api/v1/jobs/999":
            return httpx.Response(404, json={"detail": "Not found"})
        if path == "/api/v1/ghost-check":
            return httpx.Response(200, json={"report": None, "other_matches": []})
        if path == "/api/v1/companies":
            return httpx.Response(200, json=[{"name": "Acme", "active_jobs": 3}])
        if path == "/api/v1/platforms/freshness":
            return httpx.Response(200, json={"as_of": "2026-12-16T00:00:00Z", "overall": {"postings": 1}, "platforms": {}})
        if path == "/api/v1/limited":
            return httpx.Response(429)
        raise AssertionError(path)

    return httpx.MockTransport(handler)
