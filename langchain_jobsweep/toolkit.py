from typing import Any

from langchain_core.tools import BaseTool, BaseToolkit
from langchain_core.utils import secret_from_env
from pydantic import ConfigDict, Field, SecretStr

from langchain_jobsweep import _client
from langchain_jobsweep.tools import (
    JobSweepCheckJobLink,
    JobSweepGetJob,
    JobSweepIndexStats,
    JobSweepSearchCompanies,
    JobSweepSearchJobs,
)


class JobSweepToolkit(BaseToolkit):
    """Toolkit with all JobSweep tools sharing one API key.

    Setup:
        Optionally set ``JOBSWEEP_API_KEY`` (free key: https://jobsweep.works/api/key).
    """

    model_config = ConfigDict(arbitrary_types_allowed=True)

    api_key: SecretStr | None = Field(default_factory=secret_from_env("JOBSWEEP_API_KEY", default=None))
    base_url: str = _client.DEFAULT_BASE_URL
    transport: Any = Field(default=None, exclude=True)

    def get_tools(self) -> list[BaseTool]:
        shared = {"api_key": self.api_key, "base_url": self.base_url, "transport": self.transport}
        return [
            JobSweepSearchJobs(**shared),
            JobSweepGetJob(**shared),
            JobSweepCheckJobLink(**shared),
            JobSweepSearchCompanies(**shared),
            JobSweepIndexStats(**shared),
        ]
