"""LangChain tools for UK company data from the CompanyStack API."""

from __future__ import annotations

import json
from typing import Any

import httpx
from langchain_core.callbacks import CallbackManagerForToolRun
from langchain_core.tools import BaseTool, ToolException
from pydantic import BaseModel, ConfigDict, Field, PrivateAttr, SecretStr

from langchain_companystack._client import (
    API_KEY_ENV,
    DEFAULT_BASE_URL,
    CompanyStackClient,
    CompanyStackError,
)


class CompanyStackAPIWrapper(BaseModel):
    """Holds the API key and settings shared by the CompanyStack tools.

    The key is read from ``api_key`` or, when that is not set, from the
    ``COMPANYSTACK_API_KEY`` environment variable at the first call.
    """

    model_config = ConfigDict(arbitrary_types_allowed=True)

    api_key: SecretStr | None = None
    base_url: str = DEFAULT_BASE_URL
    timeout: float = 30.0
    transport: httpx.BaseTransport | None = Field(default=None, exclude=True, repr=False)
    """Optional ``httpx`` transport, for tests."""

    _client: CompanyStackClient | None = PrivateAttr(default=None)

    @property
    def client(self) -> CompanyStackClient:
        if self._client is None:
            self._client = CompanyStackClient(
                self.api_key.get_secret_value() if self.api_key else None,
                base_url=self.base_url,
                timeout=self.timeout,
                transport=self.transport,
                user_agent="langchain-companystack",
            )
        return self._client


def _dump(data: Any) -> str:
    return json.dumps(data, ensure_ascii=False, separators=(",", ":"))


class _CompanyStackTool(BaseTool):
    api_wrapper: CompanyStackAPIWrapper = Field(default_factory=CompanyStackAPIWrapper)
    handle_tool_error: bool = True

    def _call(self, method: str, *args: Any, **kwargs: Any) -> str:
        try:
            return _dump(getattr(self.api_wrapper.client, method)(*args, **kwargs))
        except (CompanyStackError, ValueError) as exc:
            raise ToolException(str(exc)) from exc


class CompanySearchInput(BaseModel):
    """Input for CompanyStackSearchTool."""

    query: str = Field(description="Words in the company name, at least 2 characters, e.g. 'tesco'.")
    limit: int = Field(default=10, ge=1, le=100, description="Results to return (the Free plan returns at most 10).")
    status: str | None = Field(default=None, description="Optional company status filter, e.g. 'active' or 'dissolved'.")


class CompanyStackSearchTool(_CompanyStackTool):
    """Search UK companies by name on the CompanyStack API.

    Setup:
        .. code-block:: bash

            pip install -U langchain-companystack
            export COMPANYSTACK_API_KEY="cs_..."

    Invocation:
        .. code-block:: python

            from langchain_companystack import CompanyStackSearchTool

            tool = CompanyStackSearchTool()
            tool.invoke({"query": "tesco", "limit": 5})
    """

    name: str = "companystack_search_companies"
    description: str = (
        "Search UK companies on the Companies House register by name. Returns matching companies with "
        "company number, name, status, type, incorporation date and registered office. Use the company "
        "number with the other CompanyStack tools."
    )
    args_schema: type[BaseModel] = CompanySearchInput

    def _run(
        self,
        query: str,
        limit: int = 10,
        status: str | None = None,
        run_manager: CallbackManagerForToolRun | None = None,
    ) -> str:
        return self._call("search_companies", query, limit=limit, status=status)


class CompanyNumberInput(BaseModel):
    """Input for the tools that take a company number."""

    company_number: str = Field(
        description="Companies House company number, e.g. '00445790' or 'SC586124'. Shorter numbers are padded."
    )


class CompanyStackCompanyTool(_CompanyStackTool):
    """Get one UK company's register profile from the CompanyStack API.

    Invocation:
        .. code-block:: python

            from langchain_companystack import CompanyStackCompanyTool

            CompanyStackCompanyTool().invoke({"company_number": "00445790"})
    """

    name: str = "companystack_get_company"
    description: str = (
        "Get a UK company's profile by company number: status, incorporation date, registered office, "
        "SIC codes, accounts and confirmation statement deadlines, previous names and counts of officers "
        "and persons with significant control."
    )
    args_schema: type[BaseModel] = CompanyNumberInput

    def _run(self, company_number: str, run_manager: CallbackManagerForToolRun | None = None) -> str:
        return self._call("get_company", company_number)


class CompanyStackOfficersTool(_CompanyStackTool):
    """List a UK company's officers from the CompanyStack API (Starter plan or credits).

    Invocation:
        .. code-block:: python

            from langchain_companystack import CompanyStackOfficersTool

            CompanyStackOfficersTool().invoke({"company_number": "00445790"})
    """

    name: str = "companystack_get_officers"
    description: str = (
        "List a UK company's officers by company number: directors, secretaries or LLP members, with "
        "roles and appointment and resignation dates. Needs the Starter API plan or pay-as-you-go credits; "
        "on a Free key it returns a message with the upgrade link."
    )
    args_schema: type[BaseModel] = CompanyNumberInput

    def _run(self, company_number: str, run_manager: CallbackManagerForToolRun | None = None) -> str:
        return self._call("get_officers", company_number)


class CompanyStackPSCTool(_CompanyStackTool):
    """List a UK company's persons with significant control (Starter plan or credits).

    Invocation:
        .. code-block:: python

            from langchain_companystack import CompanyStackPSCTool

            CompanyStackPSCTool().invoke({"company_number": "00445790"})
    """

    name: str = "companystack_get_persons_with_significant_control"
    description: str = (
        "List the persons with significant control (owners and controllers) of a UK company by company "
        "number, as recorded on the Companies House register. Needs the Starter API plan or pay-as-you-go "
        "credits; on a Free key it returns a message with the upgrade link."
    )
    args_schema: type[BaseModel] = CompanyNumberInput

    def _run(self, company_number: str, run_manager: CallbackManagerForToolRun | None = None) -> str:
        return self._call("get_persons_with_significant_control", company_number)


__all__ = [
    "API_KEY_ENV",
    "CompanyStackAPIWrapper",
    "CompanyStackCompanyTool",
    "CompanyStackOfficersTool",
    "CompanyStackPSCTool",
    "CompanyStackSearchTool",
]
