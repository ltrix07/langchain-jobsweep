# langchain-jobsweep

LangChain tools for [JobSweep](https://jobsweep.works): an index of open jobs collected directly from 100,000+ company career sites on ~99 applicant tracking platforms (3.6M jobs). Duplicates are merged into one job, and every job links to the original posting.

Give an agent the ability to search jobs by keyword, location, salary and work mode, read a full description, check whether a job link is still open, and look up companies.

## Installation

```bash
pip install -U langchain-jobsweep
```

## Credentials

The API works without a key (50 requests a day and 10 a minute per IP address). A free key raises the limit to 200 requests a day: <https://jobsweep.works/api/key>. Paid plans: <https://jobsweep.works/pricing>.

```bash
export JOBSWEEP_API_KEY="..."
```

You can also pass `api_key="..."` to any tool or to the toolkit.

## Tools

| Class | Tool name | What it does |
| --- | --- | --- |
| `JobSweepSearchJobs` | `jobsweep_search_jobs` | Full-text search with company, location, work mode, salary, age and platform filters; cursor pagination |
| `JobSweepGetJob` | `jobsweep_get_job` | One job with its description and source postings |
| `JobSweepCheckJobLink` | `jobsweep_check_job_link` | Posting history for a job URL: how long it has been open, whether it looks like a ghost job |
| `JobSweepSearchCompanies` | `jobsweep_search_companies` | Company name autocomplete with active job counts |
| `JobSweepIndexStats` | `jobsweep_index_stats` | How recently postings were verified, overall and per platform |

All tools support `invoke` and `ainvoke`. Errors (rate limit, bad key, invalid arguments) come back to the model as readable text with the next step.

## Usage

```python
from langchain_jobsweep import JobSweepSearchJobs

tool = JobSweepSearchJobs()
print(tool.invoke({"q": "python backend", "remote": "remote", "has_salary": True, "limit": 5}))
```

### Agent

```python
from langchain_jobsweep import JobSweepToolkit
from langgraph.prebuilt import create_react_agent

tools = JobSweepToolkit().get_tools()
agent = create_react_agent("anthropic:claude-sonnet-4-5", tools)

result = agent.invoke({"messages": [
    {"role": "user", "content": "Find 5 remote data engineer jobs paying over 120k USD posted in the last 30 days, with links."}
]})
print(result["messages"][-1].content)
```

## Links

- Website: <https://jobsweep.works>
- REST API: <https://jobsweep.works/api>
- For agents: <https://jobsweep.works/agents>
- MCP server: <https://github.com/ltrix07/jobsweep-mcp>

## License

MIT
