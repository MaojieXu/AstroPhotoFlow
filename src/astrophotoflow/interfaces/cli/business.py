"""Workspace selection and machine output shared by the generated tool commands."""

import json
import sys
from contextlib import AsyncExitStack, asynccontextmanager
from pathlib import Path

from fastmcp import Client

from astrophotoflow.core.config import ConfigurationError
from astrophotoflow.interfaces.cli.local import workspace_config
from astrophotoflow.interfaces.mcp.server import build_tool_catalog

_JSON_NULL = object()


def json_argument(value: str | None, option: str):
    if value is None:
        return None
    source = Path(value[1:]) if value.startswith("@") else None
    try:
        parsed = json.loads(source.read_text(encoding="utf-8-sig") if source else value)
    except (ValueError, OSError) as exc:
        raise ValueError(f"{option} expects JSON or @path to a UTF-8 file: {exc}") from exc
    return _JSON_NULL if parsed is None else parsed


@asynccontextmanager
async def tool_client(client_spec=None, workspace: Path | None = None):
    if client_spec is None:
        config_path = workspace_config(workspace)
        print(f"Workspace: {config_path.parent}", file=sys.stderr)
        client_spec = build_tool_catalog(config_path=config_path)
    async with AsyncExitStack() as stack:
        try:
            client = await stack.enter_async_context(Client(client_spec))
        except RuntimeError as exc:
            if isinstance(exc.__cause__, (ConfigurationError, OSError, ValueError)):
                raise exc.__cause__ from None
            raise
        yield client


async def call_tool(client_spec, name: str, arguments: dict, workspace: Path | None) -> None:
    payload = {key: None if value is _JSON_NULL else value
               for key, value in arguments.items() if value is not None}
    async with tool_client(client_spec, workspace) as client:
        result = await client.call_tool(name, payload, raise_on_error=False)
    if result.is_error:
        for block in result.content:
            print(getattr(block, "text", str(block)), file=sys.stderr)
        raise SystemExit(1)
    data = result.structured_content
    if data is None:
        data = [block.model_dump(mode="json", exclude_none=True) for block in result.content]
    print(json.dumps(data, ensure_ascii=False, allow_nan=False))


async def list_tools() -> None:
    tools = sorted(await build_tool_catalog().list_tools(), key=lambda tool: tool.name)
    print(json.dumps([tool.to_mcp_tool().model_dump(mode="json", by_alias=True, exclude_none=True)
                      for tool in tools], ensure_ascii=False, allow_nan=False))
