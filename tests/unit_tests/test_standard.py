from typing import Any

import httpx
from langchain_tests.unit_tests import ToolsUnitTests

from langchain_jobsweep import JobSweepSearchJobs


class TestJobSweepSearchJobsUnit(ToolsUnitTests):
    @property
    def tool_constructor(self) -> type[JobSweepSearchJobs]:
        return JobSweepSearchJobs

    @property
    def tool_constructor_params(self) -> dict[str, Any]:
        return {"api_key": "test-key", "transport": httpx.MockTransport(lambda request: httpx.Response(200, json={"items": [], "next_cursor": None}))}

    @property
    def tool_invoke_params_example(self) -> dict[str, Any]:
        return {"q": "python", "limit": 3}
