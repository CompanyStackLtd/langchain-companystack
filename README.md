# langchain-companystack

LangChain tools for the [CompanyStack API](https://companystack.co.uk/docs). Agents can search UK companies by name and read a company's register profile, officers and persons with significant control (PSC).

CompanyStack's data is a copy of public registers, mainly the Companies House register. It may be incomplete or out of date. Check anything important against the company's entry at Companies House. CompanyStack is not affiliated with or endorsed by Companies House. Contains public sector information licensed under the Open Government Licence v3.0.

## Install

```bash
pip install -U langchain-companystack
```

## API key

Create an account at <https://companystack.co.uk/signup> to get a free API key, then set it:

```bash
export COMPANYSTACK_API_KEY="cs_your_key"
```

You can also pass it in code: `CompanyStackAPIWrapper(api_key="cs_your_key")`.

## Tools

| Tool | Name the model sees | API call | Plans |
|---|---|---|---|
| `CompanyStackSearchTool` | `companystack_search_companies` | `GET /company/search` | Free (first 10 results) and above |
| `CompanyStackCompanyTool` | `companystack_get_company` | `GET /company/{number}` | Free and above |
| `CompanyStackOfficersTool` | `companystack_get_officers` | `GET /officers/company/{number}` | Starter and above, or pay-as-you-go credits |
| `CompanyStackPSCTool` | `companystack_get_persons_with_significant_control` | `GET /psc/company/{number}` | Starter and above, or pay-as-you-go credits |

Each tool returns the API's JSON as a string. When a call is not on the key's plan, the tool returns a plain message with the upgrade link instead of raising, so the agent can tell the user. A missing or refused key, a rate limit and an unknown company number are reported the same way.

## Use

```python
from langchain_companystack import CompanyStackCompanyTool, CompanyStackSearchTool

search = CompanyStackSearchTool()
print(search.invoke({"query": "tesco", "limit": 3}))

company = CompanyStackCompanyTool()
print(company.invoke({"company_number": "00445790"}))
```

All four tools at once, sharing one key:

```python
from langchain_companystack import CompanyStackToolkit

tools = CompanyStackToolkit().get_tools()
```

With an agent (any chat model that supports tool calling; this example needs `pip install langchain langchain-anthropic` and an Anthropic key):

```python
from langchain.agents import create_agent
from langchain_companystack import CompanyStackToolkit

agent = create_agent("anthropic:claude-sonnet-4-5", tools=CompanyStackToolkit().get_tools())
result = agent.invoke({"messages": [{"role": "user", "content": "When are Tesco PLC's next accounts due?"}]})
print(result["messages"][-1].content)
```

## Plans and limits

From <https://companystack.co.uk/llms.txt>, where current prices and limits are kept:

- **Free:** £0. 1,000 requests a day, 30 a minute. Search companies (top 10 results) and pull a full company profile by number.
- **Starter:** £29/month or £288/year. 10,000 requests a day, 60 a minute. Adds officers, owners (PSC) and filing history, among other things.
- **Pay as you go:** prepaid credits, from £10 for 1,000 credits, for calls your plan does not include. A standard lookup costs 1 credit.

Full details: <https://companystack.co.uk/pricing?product=api>.

## Development

```bash
pip install -e ".[test]"
pytest
```

The tests use a mocked HTTP transport and make no network calls. They include LangChain's standard tool tests (`langchain-tests`).

## Licence

MIT. See [LICENSE](LICENSE).
