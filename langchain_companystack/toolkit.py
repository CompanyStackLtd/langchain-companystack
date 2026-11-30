"""A LangChain toolkit that returns every CompanyStack tool with one shared API wrapper."""

from __future__ import annotations

from langchain_core.tools import BaseTool, BaseToolkit
from pydantic import Field

from langchain_companystack.tools import (
    CompanyStackAPIWrapper,
    CompanyStackCompanyTool,
    CompanyStackOfficersTool,
    CompanyStackPSCTool,
    CompanyStackSearchTool,
)


class CompanyStackToolkit(BaseToolkit):
    """UK company data tools: search, profile, officers and persons with significant control.

    Setup:
        .. code-block:: bash

            pip install -U langchain-companystack
            export COMPANYSTACK_API_KEY="cs_..."

    Instantiate:
        .. code-block:: python

            from langchain_companystack import CompanyStackToolkit

            tools = CompanyStackToolkit().get_tools()
    """

    api_wrapper: CompanyStackAPIWrapper = Field(default_factory=CompanyStackAPIWrapper)

    def get_tools(self) -> list[BaseTool]:
        return [
            CompanyStackSearchTool(api_wrapper=self.api_wrapper),
            CompanyStackCompanyTool(api_wrapper=self.api_wrapper),
            CompanyStackOfficersTool(api_wrapper=self.api_wrapper),
            CompanyStackPSCTool(api_wrapper=self.api_wrapper),
        ]
