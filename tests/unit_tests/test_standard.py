"""LangChain's standard unit tests for each tool."""

from __future__ import annotations

from typing import Any

from langchain_core.tools import BaseTool
from langchain_tests.unit_tests import ToolsUnitTests

from langchain_companystack import (
    CompanyStackCompanyTool,
    CompanyStackOfficersTool,
    CompanyStackPSCTool,
    CompanyStackSearchTool,
)


class _NumberToolTests(ToolsUnitTests):
    @property
    def tool_constructor_params(self) -> dict[str, Any]:
        return {}

    @property
    def tool_invoke_params_example(self) -> dict[str, Any]:
        return {"company_number": "00445790"}


class TestCompanyStackSearchToolStandard(ToolsUnitTests):
    @property
    def tool_constructor(self) -> type[BaseTool]:
        return CompanyStackSearchTool

    @property
    def tool_constructor_params(self) -> dict[str, Any]:
        return {}

    @property
    def tool_invoke_params_example(self) -> dict[str, Any]:
        return {"query": "tesco", "limit": 5, "status": "active"}


class TestCompanyStackCompanyToolStandard(_NumberToolTests):
    @property
    def tool_constructor(self) -> type[BaseTool]:
        return CompanyStackCompanyTool


class TestCompanyStackOfficersToolStandard(_NumberToolTests):
    @property
    def tool_constructor(self) -> type[BaseTool]:
        return CompanyStackOfficersTool


class TestCompanyStackPSCToolStandard(_NumberToolTests):
    @property
    def tool_constructor(self) -> type[BaseTool]:
        return CompanyStackPSCTool
