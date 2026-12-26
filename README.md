# langchain-companystack: Companies House data for LangChain agents

Four LangChain tools that let an agent look up UK companies: search by name, then read a company's register profile, its officers and its persons with significant control (PSC). The data comes from CoIntel™ by CompanyStack through the [CompanyStack API](https://companystack.co.uk/docs): one key, and no Companies House API key of your own to get.

**Who uses it.** People building agents that check a UK business before dealing with it: is it real and active, who runs it, who owns it, are its accounts overdue. Typical jobs are customer and supplier onboarding (KYB), credit control and sales research.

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

What the search returns, first match only (laid out and shortened here; read on 26 December 2026):

```json
{
  "total": 224,
  "query": "tesco",
  "results": [
    {
      "company_number": "00445790",
      "company_name": "TESCO PLC",
      "company_status": "active",
      "company_type": "Public Limited Company",
      "date_of_creation": "1947-11-27",
      "registered_office_address": "TESCO HOUSE, SHIRE PARK, KESTREL WAY, WELWYN GARDEN CITY, AL7 1GA, UNITED KINGDOM",
      "sic_codes": [{ "code": "47110", "description": "Retail sale in non-specialised stores with food, beverages or tobacco predominating" }],
      "accounts": { "next_due": "2027-08-26", "last_made_up_to": "2026-02-28", "overdue": false },
      "confirmation_statement": { "next_due": "2027-07-02", "last_made_up_to": "2026-06-18", "overdue": false },
      "mortgages": { "total_count": 9, "outstanding_count": 2 }
    }
  ]
}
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

## Other ways to use the same data

- In code: the [Python client](https://github.com/CompanyStackLtd/companystack-python) and the [JavaScript and TypeScript client](https://github.com/CompanyStackLtd/companystack-js) cover the whole API, including figures from filed accounts, health scores, KYB checks and the register change feed.
- In an assistant: the [MCP server](https://github.com/CompanyStackLtd/companystack-mcp) for Claude, Cursor and other MCP clients.
- In an agent framework: LangChain tools (this repository), [CrewAI tools](https://github.com/CompanyStackLtd/crewai-companystack) and a [Composio toolkit](https://github.com/CompanyStackLtd/composio-companystack).
- Without code: [n8n nodes](https://github.com/CompanyStackLtd/n8n-nodes-companystack) and [Clay recipes](https://github.com/CompanyStackLtd/companystack-clay).
- How this differs from the Companies House API: [the comparison](https://companystack.co.uk/compare/companies-house).

## About the data

CompanyStack's data is a copy of public registers, mainly the Companies House register. It may be incomplete or out of date. Check anything important against the company's entry at Companies House. CompanyStack is not affiliated with or endorsed by Companies House. Contains public sector information licensed under the Open Government Licence v3.0.

## Licence

MIT. See [LICENSE](LICENSE).
