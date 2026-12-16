import json
import os

import pytest

from langchain_jobsweep import JobSweepSearchJobs

pytestmark = pytest.mark.skipif(not os.environ.get("JOBSWEEP_LIVE_TESTS"), reason="set JOBSWEEP_LIVE_TESTS=1 to call the real API")


def test_live_search():
    result = json.loads(JobSweepSearchJobs().invoke({"q": "python", "limit": 2}))
    assert result["jobs"]
