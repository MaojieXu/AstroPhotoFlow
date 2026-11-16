"""Prepare the opt-in local workbench without blocking the MCP handshake."""

import asyncio
import logging
from pathlib import Path
from typing import Literal

import httpx
from fastmcp import Context
from fastmcp.dependencies import CurrentContext, Depends
from fastmcp.server.lifespan import lifespan
from pydantic import BaseModel

from astrophotoflow.client import AssetClient
from astrophotoflow.contracts.localization import Locale, WorkspaceLocale
from astrophotoflow.core import workbench
from astrophotoflow.core.config import ConfigurationError
from astrophotoflow.core.localization import localized_error, workspace_locale
from astrophotoflow.interfaces.mcp.errors import tool_error
from astrophotoflow.interfaces.mcp.lifespan import service_client, session_state

logger = logging.getLogger(__name__)


class StartupStatus(BaseModel):
    state: Literal["preparing", "ready", "failed"]
    workspace: str
    web_url: str | None = None
    detail: str | None = None


def prepare_workbench(workspace: Path) -> str:
    config = workspace / "config.toml"
    observed = workbench.status(config)
    if observed.state == "running" and observed.ready and observed.web_url:
        return observed.web_url
    if observed.state != "stopped":
        raise workbench.WorkbenchError(observed.reason or "Check the existing workbench processes and logs before reconnecting.")
    if not config.is_file() or not (workspace / "web/index.html").is_file():
        workbench.initialize(workspace, activate=False)
    else:
        workbench.prepare_runtime()
    result = workbench.start(config)
    if result.state != "completed" or not result.web_url:
        raise workbench.WorkbenchError(result.detail or "Check the workbench logs for the startup result.")
    return result.web_url


class WorkbenchStartup:
    def __init__(self, workspace: Path, language: Locale | None = None):
        self.workspace = workspace
        self.language = language
        self.http_client: AssetClient | None = None
        self.task = asyncio.create_task(self.prepare())

    async def prepare(self) -> StartupStatus:
        workspace = str(self.workspace)
        try:
            url = await asyncio.to_thread(prepare_workbench, self.workspace)
            if self.language is not None:
                await asyncio.to_thread(workbench.workspace_language, self.workspace / "config.toml", self.language)
            self.http_client = AssetClient(self.workspace / "config.toml")
        except (workbench.WorkbenchError, ConfigurationError, OSError, httpx.HTTPError) as exc:
            return StartupStatus(state="failed", workspace=workspace, detail=str(exc))
        except Exception:
            logger.exception("Unexpected workbench startup failure for %s", workspace)
            return StartupStatus(state="failed", workspace=workspace, detail="Check the MCP and workbench logs.")
        return StartupStatus(state="ready", workspace=workspace, web_url=url)

    def status(self) -> StartupStatus:
        if self.task.done():
            return self.task.result()
        return StartupStatus(state="preparing", workspace=str(self.workspace))

    def client(self) -> AssetClient:
        if self.http_client is not None:
            return self.http_client
        status = self.status()
        locale = workspace_locale(self.workspace)
        if status.state == "failed":
            fields = [{"path": "diagnostic", "message": status.detail}] if status.detail else []
            raise tool_error(localized_error(locale, "WORKBENCH_START_FAILED", "mcp_workbench_start_failed", fields=fields))
        raise tool_error(localized_error(locale, "WORKBENCH_STARTING", "mcp_workbench_starting"))


def automatic_workbench_lifespan(workspace: Path, language: Locale | None = None):
    @lifespan
    async def automatic_lifespan(server):
        startup = WorkbenchStartup(workspace, language)
        try:
            yield {"startup": startup}
        finally:
            await startup.task
            if startup.http_client is not None:
                startup.http_client.close()

    return automatic_lifespan


async def workbench_status(ctx: Context = CurrentContext()) -> StartupStatus:
    """Get automatic workbench startup status and its local web URL when ready."""
    return session_state(ctx)["startup"].status()


def workbench_language(language: Locale | None = None, *, client: AssetClient = Depends(service_client)) -> WorkspaceLocale:
    """Read or change this workspace's language (en/zh). Reload open pages after changing. 工作台 语言 中文 英文"""
    try:
        locale = workbench.workspace_language(client.config_path, language)
    except (ConfigurationError, workbench.WorkbenchError, OSError, httpx.HTTPError) as exc:
        try:
            locale = workspace_locale(client.config_path.parent)
        except ConfigurationError:
            locale = 'en'
        fields = [{"path": "diagnostic", "message": str(exc)}]
        raise tool_error(localized_error(locale, "LOCALE_UNAVAILABLE", "mcp_workspace_language_unavailable", fields=fields)) from exc
    return WorkspaceLocale(locale=locale)
