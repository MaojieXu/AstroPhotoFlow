import asyncio
from threading import Event

import pytest
from fastmcp import Client
from fastmcp.exceptions import ToolError

from astrophotoflow.interfaces.mcp import workbench
from astrophotoflow.interfaces.mcp.server import create_server


@pytest.mark.asyncio
async def test_mcp_connects_before_workbench_is_ready(monkeypatch, tmp_path):
    allow_startup = Event()
    connected = asyncio.Event()
    closed = asyncio.Event()
    url = "http://127.0.0.1:8189"

    class Service:
        def __init__(self, config_path):
            assert config_path == tmp_path / "config.toml"
            connected.set()

        def close(self):
            closed.set()

    def prepare(workspace):
        assert workspace == tmp_path
        assert allow_startup.wait(timeout=10)
        return url

    monkeypatch.setattr(workbench, "prepare_workbench", prepare)
    monkeypatch.setattr(workbench, "AssetClient", Service)
    async with Client(create_server(auto_start_workspace=tmp_path)) as client:
        try:
            assert "workbench_status" in {tool.name for tool in await client.list_tools()}
            status = await client.call_tool("workbench_status", {})
            assert status.structured_content["state"] == "preparing"
            pending = await client.call_tool("data_assets_search", {}, raise_on_error=False)
            assert pending.is_error and "WORKBENCH_STARTING" in pending.content[0].text
        finally:
            allow_startup.set()
        await asyncio.wait_for(connected.wait(), timeout=5)
        ready = await client.call_tool("workbench_status", {})
        assert ready.structured_content["web_url"] == url
    assert closed.is_set()


@pytest.mark.asyncio
async def test_startup_keeps_initialization_failure_visible(monkeypatch, tmp_path):
    def prepare(_workspace):
        raise workbench.workbench.WorkbenchError("Runtime preparation failed")

    monkeypatch.setattr(workbench, "prepare_workbench", prepare)
    startup = workbench.WorkbenchStartup(tmp_path)
    await startup.task
    assert startup.status().state == "failed"
    assert startup.status().detail == "Runtime preparation failed"
    with pytest.raises(ToolError, match="WORKBENCH_START_FAILED"):
        startup.client()
