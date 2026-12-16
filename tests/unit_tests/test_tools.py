import json

import httpx
import pytest
from langchain_core.tools import ToolException

from langchain_jobsweep import (
    JobSweepCheckJobLink,
    JobSweepGetJob,
    JobSweepIndexStats,
    JobSweepSearchCompanies,
    JobSweepSearchJobs,
    JobSweepToolkit,
)


def test_search_jobs_sends_only_given_params(transport, requests, monkeypatch):
    monkeypatch.delenv("JOBSWEEP_API_KEY", raising=False)
    tool = JobSweepSearchJobs(transport=transport)
    result = json.loads(tool.invoke({"q": "python", "remote": "remote", "limit": 5}))
    request = requests[0]
    assert dict(request.url.params) == {"q": "python", "remote": "remote", "limit": "5"}
    assert "authorization" not in request.headers
    assert request.headers["user-agent"].startswith("langchain-jobsweep/")
    assert result["next_cursor"] == "abc"
    job = result["jobs"][0]
    assert job["apply_url"] == "https://acme.example/jobs/7"
    assert "locations" not in job and "department" not in job


def test_search_jobs_flags(transport, requests):
    JobSweepSearchJobs(transport=transport).invoke({"has_salary": True, "include_closed": False})
    assert dict(requests[0].url.params) == {"has_salary": "true", "limit": "20"}
    assert "include_closed" not in requests[0].url.params


def test_api_key_param_and_env(transport, requests, monkeypatch):
    JobSweepSearchCompanies(api_key="k1", transport=transport).invoke({"q": "ac"})
    assert requests[0].headers["authorization"] == "Bearer k1"
    monkeypatch.setenv("JOBSWEEP_API_KEY", "k2")
    JobSweepSearchCompanies(transport=transport).invoke({"q": "ac"})
    assert requests[1].headers["authorization"] == "Bearer k2"


def test_get_job_truncates_description(transport):
    result = json.loads(JobSweepGetJob(transport=transport).invoke({"job_id": 7}))
    assert len(result["description"]) == 8000
    assert result["description_truncated"] is True
    assert result["sources"] == [{
        "platform": "greenhouse", "tenant": "acme", "status": "active",
        "last_seen_at": "2026-12-16T00:00:00Z", "apply_url": "https://acme.example/jobs/7",
    }]


def test_check_job_link(transport, requests):
    result = json.loads(JobSweepCheckJobLink(transport=transport).invoke({"url": "https://x.example/1"}))
    assert result == {"report": None, "other_matches": []}
    assert requests[0].url.params["url"] == "https://x.example/1"


def test_index_stats(transport):
    assert json.loads(JobSweepIndexStats(transport=transport).invoke({}))["as_of"]


async def test_async_search(transport):
    result = json.loads(await JobSweepSearchJobs(transport=transport).ainvoke({"q": "rust"}))
    assert result["jobs"][0]["id"] == 7


async def test_async_get_job_not_found(transport):
    result = await JobSweepGetJob(transport=transport).ainvoke({"job_id": 999})
    assert result.startswith("JobSweep returned HTTP 404")


@pytest.mark.parametrize(
    ("status", "text"),
    [(429, "rate limit reached"), (401, "rejected the API key"), (422, "rejected the arguments")],
)
def test_error_messages(status, text):
    tool = JobSweepSearchCompanies(
        transport=httpx.MockTransport(lambda request: httpx.Response(status, text="bad")),
    )
    assert text in tool.invoke({"q": "a"})


def test_errors_raise_when_not_handled():
    tool = JobSweepSearchCompanies(
        transport=httpx.MockTransport(lambda request: httpx.Response(429)), handle_tool_error=False,
    )
    with pytest.raises(ToolException, match="rate limit"):
        tool.invoke({"q": "a"})


def test_invalid_arguments_rejected_before_request(transport, requests):
    with pytest.raises(Exception):
        JobSweepSearchJobs(transport=transport).invoke({"limit": 500})
    assert requests == []


def test_toolkit(transport, requests):
    toolkit = JobSweepToolkit(api_key="k", transport=transport)
    tools = toolkit.get_tools()
    assert [t.name for t in tools] == [
        "jobsweep_search_jobs", "jobsweep_get_job", "jobsweep_check_job_link",
        "jobsweep_search_companies", "jobsweep_index_stats",
    ]
    tools[3].invoke({"q": "a"})
    assert requests[0].headers["authorization"] == "Bearer k"
