from astrophotoflow.interfaces.mcp.composition import tool_namespace

"Typed local tool composition; the searchable Agent view shares the full catalog."
from pathlib import Path

from fastmcp import FastMCP
from fastmcp.server.transforms.search import BM25SearchTransform

from astrophotoflow.contracts.localization import Locale
from astrophotoflow.interfaces.mcp.data import (
    assets,
    calibration,
    datasets,
    equipment,
    equipment_management,
    exports,
    imports,
    library,
    media,
    projects,
    results,
    setups,
    tasks,
    trash,
)
from astrophotoflow.interfaces.mcp.errors import ServiceErrors
from astrophotoflow.interfaces.mcp.graph import canvas, nodes, receipts
from astrophotoflow.interfaces.mcp.lifespan import configured_service_lifespan, service_lifespan
from astrophotoflow.interfaces.mcp.software import calls, packages, previews
from astrophotoflow.interfaces.mcp.workbench import automatic_workbench_lifespan, workbench_language, workbench_status

INSTRUCTIONS = "Operate the selected local AstroPhotoFlow workspace through typed data/software/graph tools.\nKnown exact names are directly callable. search_tools returns at most ten complete definitions; BM25 is keyword retrieval, not a semantic model.\nImports: inspect file facts; the external Agent decides and confirms grouping. Import exact file IDs as one asset, one dataset, or an explicit append. Import calibration sources first, then lights with fixed bindings. Dataset bindings apply to every current member. Appends use the current shared calibration. Query/wait using the original request_id; retry publication without reimport. Binding does not execute calibration.\nCanvas edits require the exact page/workflow/graph IDs and current content_token. Stop on target/content changes; query the original operation_id for an unknown result, never replay blindly. Editing does not execute the graph. ComfyUI owns files, queue, history, progress and cancellation entry.\nKeep stable asset IDs, current dataset member order and original-file protection. Preview bytes are not scientific inputs. Permanent cleanup needs a current fingerprint and explicit user authorization. Software install/uninstall retains native confirmation. Cancellation acceptance, observed process stop and unknown results are distinct.\n中文：素材 设备 集合 导入 软件 节点 画布。先检索陌生能力，已知工具直接调用。科学调用固定本次实际成员顺序、哈希、参数和校准。素材使用稳定 ID。切图或内容过期停止修改；未知结果查询原回执，不自动重发。软件安装需原生确认，永久清理需用户明确授权。\n"


INSTRUCTIONS += (
    "For large intakes, preview exact groups with data_imports_preflight, submit once and use "
    "data_tasks_wait with summary_only=true. Use workbench_language to read or set the workspace language. "
    "If the client requires listed tool names, retrieve the definition with search_tools and call through call_tool. "
    "A client notice that a direct dynamic name was not listed means its output schema was not prevalidated; "
    "check isError or the operation receipt to determine success.\n"
)


def build_tool_catalog(*, auto_start_workspace: Path | None = None, config_path: Path | None = None,
                       language: Locale | None = None) -> FastMCP:
    if auto_start_workspace is not None:
        lifespan = automatic_workbench_lifespan(auto_start_workspace, language)
    elif config_path is not None:
        lifespan = configured_service_lifespan(config_path)
    else:
        lifespan = service_lifespan
    root = FastMCP(
        "AstroPhotoFlow", instructions=INSTRUCTIONS, lifespan=lifespan, middleware=[ServiceErrors()], mask_error_details=True
    )
    if auto_start_workspace is not None:
        root.tool(workbench_status)
    root.tool(workbench_language)
    data = tool_namespace("Data")
    data.mount(assets.build_server(), namespace="assets")
    data.mount(library.build_server(), namespace="library")
    data.mount(datasets.build_server(), namespace="datasets")
    data.mount(equipment.build_server(), namespace="equipment")
    data.mount(equipment_management.build_server(), namespace="equipment_management")
    data.mount(setups.build_server(), namespace="setups")
    data.mount(projects.build_server(), namespace="projects")
    data.mount(imports.build_server(), namespace="imports")
    data.mount(tasks.build_server(), namespace="tasks")
    data.mount(exports.build_server(), namespace="exports")
    data.mount(results.build_server(), namespace="results")
    data.mount(trash.build_server(), namespace="trash")
    data.mount(calibration.build_server(), namespace="calibration")
    data.mount(media.build_server(), namespace="media")
    graph = tool_namespace("Graph")
    graph.mount(nodes.build_server(), namespace="nodes")
    graph.mount(canvas.build_server(), namespace="canvas")
    graph.mount(receipts.build_server(), namespace="receipts")
    software = tool_namespace("Software")
    software.mount(calls.build_server(), namespace="calls")
    software.mount(packages.build_server(), namespace="packages")
    software.mount(previews.build_server(), namespace="previews")
    root.mount(data, namespace="data")
    root.mount(software, namespace="software")
    root.mount(graph, namespace="graph")
    return root


def create_server(*, auto_start_workspace: Path | None = None, config_path: Path | None = None,
                  language: Locale | None = None) -> FastMCP:
    root = build_tool_catalog(auto_start_workspace=auto_start_workspace, config_path=config_path, language=language)
    visible = ["workbench_status"] if auto_start_workspace is not None else None
    root.add_transform(BM25SearchTransform(max_results=10, always_visible=visible))
    return root


def run(*, auto_start_workspace: Path | None = None, config_path: Path | None = None,
        language: Locale | None = None) -> None:
    active = server if auto_start_workspace is None and config_path is None else create_server(
        auto_start_workspace=auto_start_workspace, config_path=config_path, language=language,
    )
    active.run(show_banner=False)


server = create_server()
if __name__ == "__main__":
    run()
