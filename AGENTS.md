# AGENTS.md

AstroPhotoFlow 是基于 ComfyUI 的本地网页工作台，每个 workspace 运行两个常驻服务。外部 Agent 经平台 MCP 操作。先读[文档入口](docs/README.md)，跨模块改动先读[架构](docs/architecture.md)，文档遵循 [docs/AGENTS.md](docs/AGENTS.md)。

## 数据与工作流

保留稳定素材身份、数据集当前成员顺序、设备快照、校准及原件保护。调用开始后固定实际输入与参数。省略、null、0 不混用，预览不当科学输入，未知结果先查询、不盲目重跑。

工作流归属以[产品需求](docs/product/workflow.md)为准。具体调用／结果能力分别归 software／data，跨模块装配归 interfaces。不从历史文档恢复已取消的自研 projects/workflows、项目图管理或完整运行库。

## 仓库布局

用[架构模块表](docs/architecture.md#模块与职责)定位源码，再读改动范围附近的 `AGENTS.md`、代码与测试。前端任务先加载 [astrophotoflow-frontend](.agents/skills/astrophotoflow-frontend/SKILL.md)，后端、HTTP、MCP／CLI 与联调先加载 [astrophotoflow-backend](.agents/skills/astrophotoflow-backend/SKILL.md)。

```text
src/astrophotoflow/                    Python 领域能力与接口
frontend/packages/astrophotoflow-ui/   自研 UI
frontend/src/platform/astrophotoflow/  原生 Store、画布与事件协调
engine/ComfyUI/                        固定版本原生引擎
.agents/                               Agent Notes 与 Skills
docs/                                  产品、架构、子系统与操作文档
scripts/                               门禁与生成脚本
```

构建产物放 `.artifacts/build`、`.artifacts/dist`；`frontend/build` 是源码。根 `package.json` 是任务入口，前端依赖与锁文件在 `frontend`。

## 常用命令

环境与启动见[开发文档](docs/development.md)。在仓库根目录运行。

```powershell
uv run --locked --no-sync pytest -q --basetemp=.artifacts/pytest-<task>
pnpm test                  # 前端单元测试
pnpm typecheck             # 自研 UI 类型检查
pnpm check:boundaries      # 架构边界检查
pnpm check:docs            # 文档门禁
pnpm docs:api              # 接口生成物
pnpm build                 # 前端构建
```

按改动范围运行检查；按[测试文档](docs/testing.md)记录验证回执，说明实现、自动验证、真实运行与用户验收。

## 开发约定

- **研究与复用**。非平凡任务先读架构、模块文档、现有实现与测试；查标准库和已装依赖，必要时查官方文档或成熟源码，再决定复用还是新增。不得编造 API、引用或检索结果。
- **最小正确改动**。狭窄修改，不顺带重构、改名或格式化；不重复实现标准库或依赖已有能力；新增依赖需用户授权。
- **新增机制有依据**。分支、默认值、重试、回退、兼容层或抽象必须对应具体需求、故障、测试或仓库不变量；重要设计变更比较备选方案，没有依据就让失败清晰可见。
- **开始与需求**。核对分支与工作区，保留未提交内容；集成分支是 `dev`，提交、推送、合并按用户授权。未定产品选择询问用户，用户后续要求优先于初始需求。
- **记录与验证**。长期决策写 Agent Note，简单修复不写文档；历史 Notes 只作线索。按范围运行检查并记录回执，不声称未运行的检查通过。
- **原生能力**。复用 Vue／Pinia、画布、JSON、自动保存、本地草稿、撤销、转换、队列、进度及取消。不内置聊天、推理、模型会话或生成式模型凭据管理。
- **模块依赖**。`contracts` 只依赖标准库与 Pydantic；`core` 不依赖业务，显式迁移元数据除外。业务通过模块公开入口合作，不读其他模块私有 ORM；HTTP／CLI／MCP 共用服务能力，不直接写 SQLite；本机启停使用 core 控制入口。
- **UI 依赖**。原生通过自研 UI 包导出消费组件，UI 包不能反向导入原生单例。
- **集成与发布**。从 `dev` 开分支，通过适用检查后可本地合入 `dev`，无需 PR；合并及推送按用户授权。只做 `X.Y.Z-dev.N`，`dev` → `main` 走发布 PR，主分支合并与 tag 另行授权。

全局规则写在本文件，具体操作步骤写 Skill，避免两处重复维护。

## 运行保护

不擅自启停共享 runtime、更新正常 dev、修改默认 workspace、全局 MCP、令牌或真实素材。Siril 为独立私有 Bundle；引擎与外部集成规则见[架构](docs/architecture.md#外部集成)。

## 文档

文档只写当前状态，遵循 [docs/AGENTS.md](docs/AGENTS.md) 的单一出处、预算、双语配对、Agent Notes 与门禁规则。决定与取舍写 Note，讨论留在 PR。修改本文件后运行 `pnpm check:docs`。

## OpenWiki

`openwiki/` 是可选证据索引，不在任务开始时枚举或预加载。涉及不熟悉的架构或依赖行为时，用 `openwiki_search`、`openwiki_read` 按需检索；源码与测试始终是权威。生成页不手改，按仓库维护流程刷新。
