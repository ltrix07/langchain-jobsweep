import json
from typing import Any, Literal

import httpx
from langchain_core.callbacks import AsyncCallbackManagerForToolRun, CallbackManagerForToolRun
from langchain_core.tools import BaseTool, ToolException
from langchain_core.utils import secret_from_env
from pydantic import BaseModel, ConfigDict, Field, SecretStr

from langchain_jobsweep import _client

EmploymentType = Literal["full_time", "part_time", "contract", "temporary", "internship", "other"]


class SearchJobsInput(BaseModel):
    q: str | None = Field(default=None, max_length=200, description=(
        'Full-text query (web search syntax): "quoted phrases", OR, -exclude and (parentheses). '
        "`-word` excludes it from the whole query, or from the parentheses it stands in; "
        "unbalanced parentheses are an error. Empty means no text filter and ordering by recency."
    ))
    company: str | None = Field(default=None, max_length=200, description="Company name contains (case-insensitive).")
    location: str | None = Field(default=None, max_length=200, description=(
        "Comma-separated parts, all must match: a country name matches the parsed country, "
        "a US state its name or code, any other part the raw location (case-insensitive contains)."
    ))
    remote: Literal["remote", "hybrid", "onsite", "unknown"] | None = Field(default=None, description=(
        "Work mode: `remote`, `hybrid` or `onsite` as stated by the employer, or `unknown` for "
        "jobs that state none (about two in three)."
    ))
    employment_type: EmploymentType | None = Field(default=None, description="Exact employment type.")
    platform: str | None = Field(default=None, description="Platform key, e.g. `greenhouse`.")
    posted_after: str | None = Field(default=None, description=(
        "ISO 8601 timestamp with timezone; matches posted_at, or the time JobSweep first saw the "
        "job when the platform gives no posting date."
    ))
    max_age_days: int | None = Field(default=None, ge=1, le=3650, description=(
        "Only jobs at most this many days old, by posted_at or, without one, first_seen_at. "
        "Employers often leave postings up for months: max_age_days=90 hides those."
    ))
    has_salary: bool = Field(default=False, description="Only jobs whose posting states a salary.")
    min_salary: int | None = Field(default=None, ge=1, le=10_000_000, description=(
        "Only jobs whose posted range reaches this yearly amount in `salary_currency` (USD unless "
        "given). Hourly, daily, weekly and monthly pay is converted; a salary without a stated "
        "period never matches."
    ))
    salary_currency: str | None = Field(default=None, pattern="^[A-Za-z]{3}$", description=(
        "ISO 4217 code such as `EUR`; only jobs with a salary in it."
    ))
    include_closed: bool = Field(default=False, description="Include closed jobs.")
    cursor: str | None = Field(default=None, description="`next_cursor` from the previous page.")
    limit: int = Field(default=20, ge=1, le=100, description="Page size: up to 100 with an API key, 25 without.")


class GetJobInput(BaseModel):
    job_id: int = Field(ge=1, description="Job id from search_jobs.")


class CheckJobLinkInput(BaseModel):
    url: str = Field(description="Link to a job posting (apply or source link, or a JobSweep job link).")


class SearchCompaniesInput(BaseModel):
    q: str | None = Field(default=None, max_length=200, description="Company name contains.")
    limit: int = Field(default=10, ge=1, le=50)


class IndexStatsInput(BaseModel):
    pass


def _dump(data: Any) -> str:
    return json.dumps(data, ensure_ascii=False, separators=(",", ":"))


class JobSweepBaseTool(BaseTool):
    """Base class of the JobSweep tools: key handling and HTTP transport."""

    model_config = ConfigDict(arbitrary_types_allowed=True)

    api_key: SecretStr | None = Field(default_factory=secret_from_env("JOBSWEEP_API_KEY", default=None))
    base_url: str = _client.DEFAULT_BASE_URL
    transport: Any = Field(default=None, exclude=True)
    handle_tool_error: bool = True

    def _get(self, path: str, params: dict[str, Any] | None = None) -> Any:
        try:
            return _client.get(
                path, params,
                api_key=self.api_key.get_secret_value() if self.api_key else None,
                base_url=self.base_url, transport=self.transport,
            )
        except _client.JobSweepError as error:
            raise ToolException(str(error)) from error
        except httpx.HTTPStatusError as error:
            raise ToolException(f"JobSweep returned HTTP {error.response.status_code}: {error.response.text}") from error

    async def _aget(self, path: str, params: dict[str, Any] | None = None) -> Any:
        try:
            return await _client.aget(
                path, params,
                api_key=self.api_key.get_secret_value() if self.api_key else None,
                base_url=self.base_url, transport=self.transport,
            )
        except _client.JobSweepError as error:
            raise ToolException(str(error)) from error
        except httpx.HTTPStatusError as error:
            raise ToolException(f"JobSweep returned HTTP {error.response.status_code}: {error.response.text}") from error


class JobSweepSearchJobs(JobSweepBaseTool):
    """Search canonical (deduplicated) open jobs from company career sites.

    Returns a page of jobs and a next_cursor. Link users to the apply_url field.
    """

    name: str = "jobsweep_search_jobs"
    description: str = (
        "Search canonical (deduplicated) open jobs from 100,000+ company career sites. "
        "Returns a page of jobs and a next_cursor; link users to the apply_url field."
    )
    args_schema: type[BaseModel] = SearchJobsInput

    @staticmethod
    def _params(kwargs: dict[str, Any]) -> dict[str, Any]:
        for flag in ("has_salary", "include_closed"):
            kwargs[flag] = kwargs.get(flag) or None
        return kwargs

    def _run(self, run_manager: CallbackManagerForToolRun | None = None, **kwargs: Any) -> str:
        return _dump(_client.compact_page(self._get("/jobs", self._params(kwargs))))

    async def _arun(self, run_manager: AsyncCallbackManagerForToolRun | None = None, **kwargs: Any) -> str:
        return _dump(_client.compact_page(await self._aget("/jobs", self._params(kwargs))))


class JobSweepGetJob(JobSweepBaseTool):
    name: str = "jobsweep_get_job"
    description: str = (
        "Get one canonical job by id (from jobsweep_search_jobs) with its full description "
        "and the source postings it was merged from."
    )
    args_schema: type[BaseModel] = GetJobInput

    def _run(self, job_id: int, run_manager: CallbackManagerForToolRun | None = None) -> str:
        return _dump(_client.compact_job_detail(self._get(f"/jobs/{job_id}")))

    async def _arun(self, job_id: int, run_manager: AsyncCallbackManagerForToolRun | None = None) -> str:
        return _dump(_client.compact_job_detail(await self._aget(f"/jobs/{job_id}")))


class JobSweepCheckJobLink(JobSweepBaseTool):
    name: str = "jobsweep_check_job_link"
    description: str = (
        "Posting history for a job link: how long it has been open and whether the same title at "
        "the company appeared before. `report` is null when the link is not in the index. `status` "
        "is `unverified` when the posting's source was not re-checked for over 3 days, so JobSweep "
        "cannot confirm it is still open."
    )
    args_schema: type[BaseModel] = CheckJobLinkInput

    def _run(self, url: str, run_manager: CallbackManagerForToolRun | None = None) -> str:
        return _dump(self._get("/ghost-check", {"url": url}))

    async def _arun(self, url: str, run_manager: AsyncCallbackManagerForToolRun | None = None) -> str:
        return _dump(await self._aget("/ghost-check", {"url": url}))


class JobSweepSearchCompanies(JobSweepBaseTool):
    name: str = "jobsweep_search_companies"
    description: str = "Company autocomplete: find companies by name, with their number of active jobs."
    args_schema: type[BaseModel] = SearchCompaniesInput

    def _run(self, q: str | None = None, limit: int = 10, run_manager: CallbackManagerForToolRun | None = None) -> str:
        return _dump(self._get("/companies", {"q": q, "limit": limit}))

    async def _arun(self, q: str | None = None, limit: int = 10, run_manager: AsyncCallbackManagerForToolRun | None = None) -> str:
        return _dump(await self._aget("/companies", {"q": q, "limit": limit}))


class JobSweepIndexStats(JobSweepBaseTool):
    name: str = "jobsweep_index_stats"
    description: str = (
        "How recently open postings were verified: the share of open postings last seen open at "
        "the source within 24 hours, 3 days and 7 days, overall and per platform (`seen_*` counts "
        "out of `postings`). Rebuilt about every two hours; `as_of` says when."
    )
    args_schema: type[BaseModel] = IndexStatsInput

    def _run(self, run_manager: CallbackManagerForToolRun | None = None) -> str:
        return _dump(self._get("/platforms/freshness"))

    async def _arun(self, run_manager: AsyncCallbackManagerForToolRun | None = None) -> str:
        return _dump(await self._aget("/platforms/freshness"))
