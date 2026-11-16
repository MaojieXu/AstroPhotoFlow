"""Local workspace/runtime control; business commands are generated from MCP."""

import json
import os
import sys
import webbrowser
from pathlib import Path
from typing import Annotated

from cyclopts import App, Parameter

from astrophotoflow.contracts.localization import Locale
from astrophotoflow.core import workbench
from astrophotoflow.core.config import resolve_config_path


def workspace_config(workspace: Path | None) -> Path:
    return (workspace.expanduser() / "config.toml").resolve() if workspace else resolve_config_path()


def register_local(app: App) -> None:
    runtime = App(name="runtime", help="Prepare the fixed local CPU runtime.")
    workspace_app = App(name="workspace", help="Manage local workspace configuration.")
    env_app = App(name="env", help="Inspect the local environment; read-only.")
    app.command(runtime)
    app.command(workspace_app)
    app.command(env_app)

    @runtime.command(name="prepare")
    def runtime_prepare(*, reuse_only: bool = False) -> None:
        print(json.dumps(workbench.prepare_runtime(reuse_only=reuse_only), ensure_ascii=False, indent=2))

    @workspace_app.command(name="create")
    def create(*, workspace: Path, service_port: int | None = None, comfyui_port: int | None = None,
               frontend_assets: Path | None = None) -> None:
        result = workbench.create_workspace(workspace, service_port, comfyui_port, frontend_assets=frontend_assets)
        frontend_ready = (result.parent / "web/index.html").is_file()
        print(json.dumps({
            "workspace": str(result.parent), "config_path": str(result), "frontend_ready": frontend_ready,
            "next_step": None if frontend_ready else "Run apf init --workspace <workspace> --no-activate before starting.",
        }, ensure_ascii=False, indent=2))

    @env_app.command(name="doctor")
    def env_doctor(*, workspace: Path | None = None, as_json: bool = False) -> None:
        checks = workbench.doctor_checks(workspace)
        failed = [item for item in checks if item["status"] == "fail"]
        if as_json:
            print(json.dumps({"ok": not failed, "checks": checks}, ensure_ascii=False, indent=2))
        else:
            for item in checks:
                print(f"{item['status'].upper():<4} {item['name']:<20} {item['detail']}")
        if failed:
            raise SystemExit(1)

    @workspace_app.command(name="language")
    def language(*, workspace: Path | None = None, language: Locale | None = None) -> None:
        """Read or change the workspace language (en/zh). Reload open pages to apply it."""
        target = workspace_config(workspace)
        locale = workbench.workspace_language(target, language)
        print(json.dumps({"workspace": str(target.parent), "language": locale}, ensure_ascii=False))

    @app.command(name="init")
    def initialize(
        *,
        workspace: Path | None = None,
        service_port: int | None = None,
        comfyui_port: int | None = None,
        frontend_assets: Path | None = None,
        reuse_runtime: bool = False,
        activate: bool = True,
    ) -> None:
        if workspace is None:
            text = input("请输入 AstroPhotoFlow workspace 路径：").strip()
            if not text:
                raise workbench.WorkbenchError("workspace 路径不能为空。")
            workspace = Path(text)
        result = workbench.initialize(
            workspace, service_port, comfyui_port, frontend_assets=frontend_assets, activate=activate, reuse_runtime=reuse_runtime
        )
        print(f"workspace 已准备：{result.parent}")

    @app.command(name="status")
    def status(*, workspace: Path | None = None) -> None:
        result = workbench.status(workspace_config(workspace))
        print(result.model_dump_json(indent=2))
        if result.state in {"partial", "unknown"}:
            raise SystemExit(1)

    @app.command(name="start")
    def start(
        *,
        workspace: Path | None = None,
        open_browser: Annotated[
            bool, Parameter(name="--open", negative=(), help="Open the ready workbench in the default browser.")
        ] = False,
    ) -> None:
        result = workbench.start(workspace_config(workspace))
        print(result.model_dump_json(indent=2))
        if result.state != "completed":
            raise SystemExit(1)
        if result.web_url:
            if sys.stderr.isatty():
                print(f"工作台已就绪：{result.web_url}", file=sys.stderr)
            if open_browser:
                try:
                    opened = webbrowser.open(result.web_url)
                except (webbrowser.Error, OSError):
                    opened = False
                if not opened:
                    print(f"无法自动打开浏览器，请手动访问：{result.web_url}", file=sys.stderr)

    @app.command(name="stop")
    def stop(*, workspace: Path | None = None) -> None:
        result = workbench.stop(workspace_config(workspace))
        print(result.model_dump_json(indent=2))
        if result.state != "completed":
            raise SystemExit(1)

    @app.command(name="restart")
    def restart(*, workspace: Path | None = None) -> None:
        result = workbench.restart(workspace_config(workspace))
        print(result.model_dump_json(indent=2))
        if result.state != "completed":
            raise SystemExit(1)

    @app.command(name="mcp")
    def mcp(*, auto_start: bool = False, workspace: Path | None = None, language: Locale | None = None) -> None:
        from astrophotoflow.interfaces.mcp.server import run

        target = (workspace or Path.home() / ".astrophotoflow").expanduser().resolve() if auto_start else None
        config_path = workspace_config(workspace) if not auto_start and (workspace is not None or language is not None) else None
        if config_path is not None and language is not None:
            workbench.workspace_language(config_path, language)
        run(auto_start_workspace=target, config_path=config_path, language=language if auto_start else None)

    @app.command(name="mcp-config")
    def mcp_config(*, workspace: Path | None = None) -> None:
        executable = Path(sys.executable).with_name("apf.exe" if os.name == "nt" else "apf").resolve(strict=True)
        config = workspace_config(workspace)
        if os.name == "nt":
            quote = lambda value: "'" + str(value).replace("'", "''") + "'"
            command = "codex mcp add astrophotoflow --env " + quote(f"ASTROPHOTOFLOW_CONFIG={config}")
            command += " -- " + quote(executable) + " mcp"
        else:
            from shlex import quote

            command = f"codex mcp add astrophotoflow --env {quote(f'ASTROPHOTOFLOW_CONFIG={config}')} -- {quote(str(executable))} mcp"
        print(command)
