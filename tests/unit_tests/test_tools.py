from __future__ import annotations

import json
from typing import Any

import httpx
import pytest
from pydantic import SecretStr

from langchain_companystack import (
    CompanyStackAPIWrapper,
    CompanyStackCompanyTool,
    CompanyStackError,
    CompanyStackOfficersTool,
    CompanyStackPSCTool,
    CompanyStackSearchTool,
    CompanyStackToolkit,
    normalise_company_number,
)

UPGRADE = {
    "error": "This endpoint needs the Starter API plan or above",
    "code": "plan_upgrade_required",
    "product": "api",
    "current_plan": "free",
    "required_plan": "starter",
    "upgrade_url": "https://companystack.co.uk/pricing?product=api",
    "message": "This endpoint needs the Starter API plan or above",
}


class Recorder:
    def __init__(self, status: int = 200, body: Any = None, headers: dict[str, str] | None = None) -> None:
        self.status = status
        self.body = body if body is not None else {"ok": True}
        self.headers = headers or {}
        self.requests: list[httpx.Request] = []

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        return httpx.Response(self.status, json=self.body, headers=self.headers)


def wrapper(recorder: Recorder) -> CompanyStackAPIWrapper:
    return CompanyStackAPIWrapper(api_key=SecretStr("cs_test_key"), transport=httpx.MockTransport(recorder))


def test_search_sends_query_and_bearer_key() -> None:
    rec = Recorder(body={"total": 1, "limit": 5, "offset": 0, "results": [{"company_number": "00445790"}]})
    out = CompanyStackSearchTool(api_wrapper=wrapper(rec)).invoke({"query": " tesco ", "limit": 5})
    req = rec.requests[0]
    assert req.url.path == "/company/search"
    assert req.url.params["q"] == "tesco"
    assert req.url.params["limit"] == "5"
    assert "status" not in req.url.params
    assert req.headers["Authorization"] == "Bearer cs_test_key"
    assert req.url.host == "api.companystack.co.uk"
    assert json.loads(out)["results"][0]["company_number"] == "00445790"


@pytest.mark.parametrize(
    ("tool_cls", "path"),
    [
        (CompanyStackCompanyTool, "/company/00445790"),
        (CompanyStackOfficersTool, "/officers/company/00445790"),
        (CompanyStackPSCTool, "/psc/company/00445790"),
    ],
)
def test_number_tools_call_the_right_path(tool_cls: type, path: str) -> None:
    rec = Recorder(body={"company_number": "00445790"})
    tool = tool_cls(api_wrapper=wrapper(rec))
    tool.invoke({"company_number": "445790"})
    assert rec.requests[0].url.path == path


def test_plan_upgrade_is_returned_as_a_plain_message() -> None:
    rec = Recorder(status=403, body=UPGRADE)
    out = CompanyStackOfficersTool(api_wrapper=wrapper(rec)).invoke({"company_number": "00445790"})
    assert "not included in the API key's plan" in out
    assert "https://companystack.co.uk/pricing?product=api" in out
    assert "current plan: free" in out


def test_bad_key_explains_how_to_get_a_free_key() -> None:
    rec = Recorder(status=401, body={"error": "Invalid API key", "code": "invalid_api_key"})
    out = CompanyStackCompanyTool(api_wrapper=wrapper(rec)).invoke({"company_number": "00445790"})
    assert "https://companystack.co.uk/signup" in out
    assert "COMPANYSTACK_API_KEY" in out


def test_rate_limit_reports_retry_after() -> None:
    rec = Recorder(status=429, body={"error": "Too many requests"}, headers={"Retry-After": "12"})
    out = CompanyStackCompanyTool(api_wrapper=wrapper(rec)).invoke({"company_number": "00445790"})
    assert "12 seconds" in out


def test_missing_key_message(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("COMPANYSTACK_API_KEY", raising=False)
    out = CompanyStackCompanyTool().invoke({"company_number": "00445790"})
    assert "No CompanyStack API key" in out
    assert "https://companystack.co.uk/signup" in out


def test_key_from_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("COMPANYSTACK_API_KEY", "cs_env_key")
    rec = Recorder()
    w = CompanyStackAPIWrapper(transport=httpx.MockTransport(rec))
    CompanyStackCompanyTool(api_wrapper=w).invoke({"company_number": "SC586124"})
    assert rec.requests[0].headers["Authorization"] == "Bearer cs_env_key"


def test_invalid_number_is_refused_without_a_request() -> None:
    rec = Recorder()
    out = CompanyStackCompanyTool(api_wrapper=wrapper(rec)).invoke({"company_number": "not a number!"})
    assert "is not a UK company number" in out
    assert rec.requests == []


def test_short_search_is_refused() -> None:
    rec = Recorder()
    out = CompanyStackSearchTool(api_wrapper=wrapper(rec)).invoke({"query": "a"})
    assert "at least 2 characters" in out
    assert rec.requests == []


def test_api_key_is_not_in_repr() -> None:
    w = CompanyStackAPIWrapper(api_key=SecretStr("cs_secret_value"))
    assert "cs_secret_value" not in repr(w)
    assert "cs_secret_value" not in repr(CompanyStackCompanyTool(api_wrapper=w))


def test_toolkit_shares_one_wrapper() -> None:
    w = wrapper(Recorder())
    tools = CompanyStackToolkit(api_wrapper=w).get_tools()
    assert [t.name for t in tools] == [
        "companystack_search_companies",
        "companystack_get_company",
        "companystack_get_officers",
        "companystack_get_persons_with_significant_control",
    ]
    assert all(t.api_wrapper is w for t in tools)  # type: ignore[attr-defined]


@pytest.mark.parametrize(
    ("raw", "expected"),
    [("445790", "00445790"), ("sc586124", "SC586124"), ("SC 5861", "SC005861"), ("OC301234", "OC301234")],
)
def test_normalise_company_number(raw: str, expected: str) -> None:
    assert normalise_company_number(raw) == expected


def test_client_error_carries_status_and_upgrade_url() -> None:
    rec = Recorder(status=403, body=UPGRADE)
    with pytest.raises(CompanyStackError) as info:
        wrapper(rec).client.get_officers("00445790")
    assert info.value.status == 403
    assert info.value.code == "plan_upgrade_required"
    assert info.value.upgrade_url == "https://companystack.co.uk/pricing?product=api"
