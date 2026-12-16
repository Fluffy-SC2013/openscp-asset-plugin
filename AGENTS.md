# ASSET 项目约定

每次开始项目工作，先运行 `kanban status --json` 和 `kanban pull --json`，确认项目为 ASSET，阅读相关需求和验收条件，再开始修改。按最新版本领取任务，验证后同步结果。无法连接时说明原因，不虚报同步状态。

模型、渲染与版本快照放在项目根目录 tmp/ 下，禁止覆盖既有基线。当前只开发 LOD1。预算按 concept/budgets.json 的建筑类别和三角面口径验收。
