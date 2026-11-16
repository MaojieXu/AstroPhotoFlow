"""Change the workspace's existing ComfyUI language preference."""

from pathlib import Path

import httpx
from filelock import FileLock, Timeout

from astrophotoflow.contracts.localization import Locale
from astrophotoflow.core.config import load_settings, resolve_config_path
from astrophotoflow.core.localization import workspace_locale, write_stopped_workspace_locale

from . import observations
from .errors import WorkbenchError


def workspace_language(config_path: Path, language: Locale | None = None) -> Locale:
    config_path = resolve_config_path(config_path)
    workspace = load_settings(config_path).workspace
    if language is None:
        return workspace_locale(workspace)

    run = workspace / "run"
    run.mkdir(exist_ok=True)
    try:
        with FileLock(str(run / "control.lock"), timeout=0):
            observed = observations.status(config_path)
            if observed.state == "running" and observed.ready and observed.web_url:
                # Use ComfyUI's settings writer while it owns the settings file.
                # Reading first also rejects malformed native preferences.
                workspace_locale(workspace)
                httpx.post(f"{observed.web_url}/api/settings/Comfy.Locale", json=language, timeout=5).raise_for_status()
            elif observed.state == "stopped" and not observed.processes:
                write_stopped_workspace_locale(workspace, language)
            else:
                raise WorkbenchError(observed.reason or "Check the workspace status before changing its language.")
    except Timeout as exc:
        raise WorkbenchError("A workbench control operation is active; check its status before changing the language.") from exc
    return workspace_locale(workspace)
