# 页面 Schema 爬虫（crawl_page_schema）设计文档

> 路径：`apps/tools/crawl_page_schema.py`
> 适用系统：WMS / OMS（通过 `--system` 切换）
> 文档版本：v0.1.2  日期：2026-06-29

---

## 1. 背景与目标

### 1.1 背景

`ai-test-platform` 是一套基于「操作手册 + 页面 Schema + AI 规划器」的端到端 UI 自动化测试平台。整体数据流：

```
operation_word/*.docx (人工业务知识)
        │
        ▼
knowledge/operation_doc_index.json   (操作步骤语义索引，已有)
        │
        ├──────────────┐
        ▼              ▼
page_schema/<sys>/*.json   ←  本次需求：crawl_page_schema.py 自动产出
        │
        ▼
planner / runner / validators  →  生成可执行的 Playwright 用例
```

`planner` 需要把"操作步骤里的字段名"映射到"真实页面上的 DOM 选择器"。没有页面 Schema，AI 只能瞎猜 selector，稳定性极差。

本工具产出的 `page_schema` 属于页面结构原始层，后续由上游知识构建流程决定是否同步进入 `knowledge/<system>/pages/`。本工具本身不直接改写 `knowledge/` 目录。

### 1.2 目标

提供一个可重复运行的 CLI 工具，登录 WMS / OMS 后台后，按菜单顺序遍历可访问页面，**为每个页面产出一份结构化的 JSON Schema**。WMS 与 OMS 都是正式设计范围，通过 `--system` 选择不同的登录策略、菜单遍历策略和产物目录。Schema 覆盖：

- 页面路由 / 菜单路径 / 标题
- 表单字段（label、name、占位、类型、是否必填、可选项）
- 表格列（title、dataIndex/对应字段）
- 按钮 / 工具栏动作（文本、可见性、危险标记）
- 弹窗 / Tab / 分页器等结构性容器
- 稳定选择器候选（`data-*` / `id` / `aria-label` / 文本锚点）

### 1.3 非目标（本次不做）

- 不做"业务流程录制"（那是 `flows/` 模块的事）
- 不做断言生成 / 不替代手工编写用例
- 不去爬 OMS / WMS 后端接口字段（接口侧另有抓包工具）
- 不做权限矩阵分析（仅按当前账号的可见菜单遍历）

---

## 2. 需求范围与约束

### 2.1 入参（CLI）

参照用户使用的命令行：

```bash
python apps/tools/crawl_page_schema.py \
    --system wms \
    --url "http://uat.wms.clowark.com" \
    --headed \
    --login-wait-ms 30000 \
    --page-wait-ms 3000 \
    --max-pages 20
```

| 参数 | 必填 | 默认 | 说明 |
|------|------|------|------|
| `--system` | 是 | - | `wms` / `oms`，决定登录策略、产物目录、菜单规则 |
| `--url` | 否 | 读 `.env` 中 `<SYS>_<ENV>_BASE_URL` | 强制覆盖站点根 URL |
| `--env` | 否 | 读 `.env` 中 `AI_TEST_ENV` | `dev`/`sit`/`uat`/`prod`，用于选取账号 |
| `--headed` | 否 | 跟 `.env` 中 `<SYS>_<ENV>_HEADLESS` 联动 | 加上则强制有头浏览器；不加则沿用 `.env` 中 `<SYS>_<ENV>_HEADLESS` |
| `--login-wait-ms` | 否 | 30000 | 自动登录失败时，留给人工补登录（含验证码）的窗口期 |
| `--page-wait-ms` | 否 | 3000 | 每个页面打开后等待网络空闲 / 渲染完成的额外等待 |
| `--max-pages` | 否 | 50 | 安全阀，单次最多抓多少个页面，防止误爬 |
| `--include` | 否 | - | 菜单关键字白名单（多次可叠加），用于聚焦抓取 |
| `--exclude` | 否 | - | 菜单关键字黑名单（多次可叠加），用于排除"系统设置/日志"等无关页 |
| `--resume` | 否 | `False` | 是否跳过已存在的 schema 文件（断点续爬） |
| `--out-dir` | 否 | `page_schema/<system>/` | 产物输出根目录 |

### 2.2 运行环境

- Python 3.11+（沿用项目 `.venv`）
- Playwright（Chromium）
- Windows 11 / macOS 均可跑
- 账号、URL、超时等敏感信息一律读 `.env`，不在代码或日志中写明文密码

### 2.3 关键约束

1. **零侵入**：只读站点，不点"删除/提交"按钮，不改任何业务数据
2. **可重复**：同一站点 + 同一账号多次运行，业务结构产物稳定。参与比对的 Schema 内容需保持一致，运行期元数据不纳入 hash 对比
3. **可恢复**：登录态丢失时自动重新登录；偶发渲染失败时跳过并记录
4. **可观测**：核心节点（登录、菜单发现、页面抓取）必须有含业务主键的 INFO 日志

---

## 3. 整体架构

### 3.1 模块拆分

```
apps/tools/crawl_page_schema.py        # CLI 入口（薄壳，只做参数解析 + 编排）
core/
├── config.py                          # .env 加载 + 环境/账号选择（公用）
├── browser.py                         # Playwright 上下文管理（公用）
└── logging.py                         # 统一日志（公用）
apps/<system>/
├── login.py                           # 系统专属登录策略
├── menu_walker.py                     # 系统专属菜单遍历策略
└── selectors.py                       # 系统专属基础选择器常量
apps/tools/
└── schema_extractor.py                # 通用 DOM → Schema 抽取器（系统无关）
page_schema/<system>/<route_slug>.json # 产物
```

> 现状：`apps/wms`、`apps/oms`、`apps/tools`、`core`、`sdk` 等目录都是空的。本设计要求落地 `core/config.py`、`core/browser.py`、`core/logging.py`、`apps/tools/schema_extractor.py`、`apps/tools/crawl_page_schema.py`，并分别实现 `apps/wms/login.py`、`apps/wms/menu_walker.py`、`apps/oms/login.py`、`apps/oms/menu_walker.py`。WMS 与 OMS 的差异通过系统专属 Adapter 收敛，不在通用抽取器里写死业务分支。

### 3.2 调用链路（时序）

```
CLI 入口
  │ 解析参数 → 校验
  ▼
core.config.load_env(system, env)
  │ 得到 BaseURL / 账号 / 超时 / Headless
  ▼
core.browser.launch_context(headless, timeout)
  │ 启动 Playwright Chromium，开新 context
  ▼
apps.<system>.login.login(page, creds, login_wait_ms)
  │ 自动填账号密码 → 提交；失败/有验证码则提示人工，等待 login_wait_ms
  │ 返回登录后落地页 URL
  ▼
apps.<system>.menu_walker.discover_routes(page, include, exclude, max_pages)
  │ 解析左侧菜单树 → 拉平成 [(menu_path, route_url)] 列表
  ▼
for route in routes:                              # 主循环
    page.goto(route.url) → wait page_wait_ms
    schema = apps.tools.schema_extractor.extract(page, ctx)
    write json → page_schema/<system>/<slug>.json
    INFO 日志：路由 + 字段数 + 表格列数 + 按钮数
  │
  ▼
生成汇总清单 page_schema/<system>/_index.json
```

---

## 4. 产物：Page Schema JSON 结构

### 4.1 文件命名

```
page_schema/<system>/<menu_slug>__<route_slug>.json
```

例：`page_schema/wms/仓配管理__入库单__入库单列表.json`

命名约束：

- 文件名保留中文语义，便于人工检索
- 需要对 Windows 非法字符做归一化替换，如 `/ \ : * ? " < > |` 统一替换为 `_`
- 若文件名超过安全长度，追加短 hash 截断，避免落盘失败
- `_index.json` 中始终保留原始 `menuPath` 与 `route`，文件名仅作为落盘名，不作为唯一业务主键

### 4.2 单个 Schema 字段定义

```json
{
  "schemaVersion": "1.0",
  "system": "WMS",
  "capturedAt": "2026-06-29T10:23:11+08:00",
  "menuPath": ["仓配管理", "入库单", "入库单列表"],
  "route": "/warehouse/inbound/list",
  "title": "入库单列表",
  "url": "http://uat.wms.clowark.com/#/warehouse/inbound/list",

  "searchForm": {
    "fields": [
      {
        "label": "入库单号",
        "name": "receivingCode",
        "type": "input",
        "placeholder": "请输入入库单号",
        "required": false,
        "selector": {
          "primary": "[data-test='receivingCode']",
          "fallback": "input[placeholder='请输入入库单号']"
        }
      },
      {
        "label": "单据状态",
        "name": "status",
        "type": "select",
        "required": false,
        "options": [
          {"label": "待审核", "value": "PENDING"},
          {"label": "已审核", "value": "APPROVED"}
        ],
        "selector": { "primary": "...", "fallback": "..." }
      }
    ]
  },

  "toolbar": [
    {
      "text": "新增入库单",
      "kind": "primary",
      "danger": false,
      "selector": { "primary": "button:has-text('新增入库单')" }
    },
    {
      "text": "导出",
      "kind": "default",
      "selector": { "primary": "..." }
    }
  ],

  "table": {
    "selector": ".el-table",
    "columns": [
      { "title": "入库单号", "dataIndex": "receivingCode", "sortable": true },
      { "title": "单据状态", "dataIndex": "status" }
    ],
    "rowActions": [
      { "text": "详情", "selector": "..." },
      { "text": "编辑", "selector": "..." }
    ],
    "pagination": {
      "exists": true,
      "selector": ".el-pagination",
      "sizes": [10, 20, 50, 100]
    }
  },

  "tabs": [
    { "text": "全部", "active": true, "selector": "..." },
    { "text": "待审核", "active": false, "selector": "..." }
  ],

  "modals": [],

  "rawAnchors": {
    "uniqueIds": ["app-main"],
    "dataTestIds": ["receivingCode", "status"]
  },

  "warnings": []
}
```

说明：

- `capturedAt` 属于运行元数据，用于排查问题，不参与“结构稳定性”比对
- 若后续需要做产物 hash 校验，应基于去除运行期元数据后的规范化 JSON
- 本期 Schema 聚焦页面结构、字段、按钮、表格、Tab、分页、初始弹窗，不扩展到按钮点击后的二级跳转页面

### 4.3 汇总清单 `_index.json`

```json
{
  "system": "WMS",
  "capturedAt": "2026-06-29T10:30:00+08:00",
  "baseUrl": "http://uat.wms.clowark.com",
  "account": "wms2026",
  "totalRoutes": 18,
  "succeeded": 17,
  "failed": 1,
  "routes": [
    {
      "menuPath": ["仓配管理", "入库单", "入库单列表"],
      "route": "/warehouse/inbound/list",
      "file": "仓配管理__入库单__入库单列表.json",
      "status": "ok",
      "fieldCount": 6,
      "columnCount": 12,
      "buttonCount": 5
    }
  ]
}
```

说明：`_index.json` 属于运行清单，允许包含时间、账号、成功失败统计等运行态信息，不参与页面结构 hash 对比。

---

## 5. 关键策略详解

### 5.1 登录策略（`apps/wms/login.py`）

1. `page.goto(<base>/<login_path>)`
2. 等待登录表单可见（输入框、密码框、登录按钮）
3. 自动填账号密码 → 点击登录
4. 等待跳转到首页（URL 不再含 `/login`，或出现侧边菜单根节点）
5. **失败兜底**：若 `login_wait_ms` 时间窗内未跳转（含验证码场景）
   - 终端打印提示："请在浏览器内手动完成登录，倒计时 30s"
   - 期间持续轮询是否跳出登录页
6. 成功后：
   - 读取 `localStorage` / `cookies` 落盘到 `artifacts/auth/<system>_<env>.json`，供下次免登录复用
   - INFO 日志：`登录成功, system:WMS, account:wms2026`

### 5.2 菜单发现（`apps/wms/menu_walker.py`）

1. 优先策略：解析左侧 `.el-menu`（或对应组件）DOM，递归拿到所有叶子节点的 `路由 URL + 菜单层级`
2. 兜底策略：若菜单结构异常，回退到从前端路由表（如 `window.__appRoutes__` 或 `axios` 拦截）拿
3. 应用 `--include` / `--exclude` 过滤
4. 截断到 `--max-pages`
5. **不点击会触发业务动作的菜单项**（如"批量删除"独立菜单——通过文案黑名单兜底）

### 5.3 Schema 抽取（`apps/tools/schema_extractor.py`）

系统无关。对当前 `page` 做以下事情：

| 区域 | 识别策略 |
|------|---------|
| 标题 | 取面包屑最后一段 / 或 `document.title` |
| 搜索表单 | 找 `form` 内的 `label + input/select/datepicker` 组合 |
| 工具栏 | 表格上方紧邻的 `<button>` 组 |
| 表格 | `.el-table` / `<table>`；列从 `thead th` 取 |
| 行操作 | 表格末列 `button / a` 文本 |
| 分页 | `.el-pagination` |
| Tab | `.el-tabs__item` |
| 弹窗 | 不主动触发弹窗；只记录页面初始可见的弹窗（一般为 0） |

补充约束：

- 本期只抽取“页面初始可见态”可直接观测到的结构
- 上传、下载、Tree、日期范围、多选等复杂控件，若页面初始 DOM 可识别，则按字段类型记录；若需要额外交互后才能暴露，不在本期主动触发
- Dialog 仅记录初始已展示弹窗，不主动点击“新增/详情/编辑”打开二级弹窗

**选择器优先级**（生成 `selector.primary` 时按此顺序）：

1. `data-test-id` / `data-testid` / `data-qa`
2. `id`（排除随机后缀）
3. `aria-label`
4. 文本锚点 `:has-text("xxx")`
5. CSS 路径（最后兜底，标注 `fragile: true`）

### 5.4 异常处理

| 场景 | 行为 |
|------|------|
| 登录失败超时 | 写入 `_index.json` 的 `failed`，整次任务退出码 1 |
| 单个页面 `goto` 超时 | 截图到 `artifacts/<run_id>/<slug>.png`；该页面 `status=error`；继续下一页 |
| Schema 抽取异常 | 同上，并把异常堆栈写到 `warnings` |
| 网络断开 | 整批暂停，连续重试 3 次后退出 |
| 用户 Ctrl+C | 当前页面 schema 落盘后优雅退出 |

### 5.5 日志规范（遵循全局 WMS 规范）

```python
log.info("开始抓取页面 schema, system:%s, route:%s, menuPath:%s", system, route, "/".join(menu_path))
log.info("页面 schema 抓取完成, route:%s, fieldCount:%d, columnCount:%d, buttonCount:%d",
         route, len(fields), len(columns), len(buttons))
log.error("页面 schema 抓取失败, route:%s, err:%s", route, exc_info=True)
```

- 入参 INFO 必带业务主键（system / route / account）
- ERROR 必带 `exc_info=True`，并伴随截图归档
- 严禁在 for 循环中无意义打印（如 `log.info("loop %d", i)`）

### 5.6 可观测性边界

本工具仅对“页面 Schema 抓取”子流程负责，可观测性边界如下：

- 本期必须输出：登录日志、菜单发现日志、逐页面进入/完成日志、异常堆栈、失败截图、汇总清单
- 本期可选输出：Playwright Trace
- 本期不强制输出：浏览器 Console、完整网络请求明细、AI 决策过程
- 上述更完整的执行观测项，归属后续 `execution/report` 模块统一建设

---

## 6. 配置约定（`.env`）

复用现有键，无需新增。运行 `--system wms --env uat` 时实际生效的键：

| 变量 | 用途 |
|------|------|
| `WMS_UAT_BASE_URL` | 站点根（被 `--url` 覆盖） |
| `WMS_UAT_USERNAME` / `WMS_UAT_PASSWORD` | 自动登录 |
| `WMS_UAT_LOGIN_PATH` | 登录页路径 |
| `WMS_UAT_HEADLESS` | 是否有头（被 `--headed` 覆盖） |
| `AI_TEST_UAT_TIMEOUT_MS` | Playwright 默认超时 |

OMS 同理映射 `OMS_<ENV>_*`。

---

## 7. 风险与开放问题

| # | 风险 | 缓解方案 |
|---|------|---------|
| R1 | 菜单是异步懒加载，首次进入菜单为空 | 登录后增加 `wait_for_selector('.el-menu-item', timeout=login_wait_ms)` |
| R2 | 同一页面 hash 路由不变但内部有多 Tab 子表，抓 schema 时只覆盖第一个 Tab | 第二期：递归遍历 Tab，每个 Tab 一份 schema（文件名追加 tab 名） |
| R3 | 验证码 / 滑块 | 当前依赖 `--login-wait-ms` 给人工窗口；后续考虑接入打码服务（合规问题需先评审） |
| R4 | data-test-id 覆盖率不足，导致 selector 全是 CSS 路径 | 输出报告时标注 `fragile_rate`，反推前端补 testid |
| R5 | 部分页面打开会自动触发"今日待办"弹窗 | 抓取前先 `Esc` 键关闭已知干扰弹窗（白名单兜底） |
| O1 | 是否需要把"按钮 → 点击后跳转的子页面"也纳入抓取？ | 本期不做，仅记录文本；二期评估 |
| O2 | 是否要把抓取产物 diff 后自动提 issue（前端字段变更告警）？ | 后续接 CI 时再说 |

---

## 8. 里程碑

| 阶段 | 内容 | 交付物 |
|------|------|--------|
| M1（本周） | 核心通路打通：WMS 登录 + 菜单遍历 + 单页 schema 落盘 | 能产出 `page_schema/wms/*.json` 至少 5 个页面 |
| M2 | 核心通路打通：OMS 登录 + 菜单遍历 + 单页 schema 落盘 | 能产出 `page_schema/oms/*.json` 至少 5 个页面 |
| M3 | 选择器优先级 + 异常截图 + `_index.json` + 命名归一化 | WMS / OMS 均可完整跑通 `--max-pages 20`，失败率 <10% |
| M4 | 接入 planner 消费 Schema | planner 能根据 schema 生成可执行 selector |

---

## 9. 验收标准

1. 在 UAT 环境分别执行 WMS / OMS 抓取命令，能在 `page_schema/wms/` 与 `page_schema/oms/` 下各产出 ≥ 15 个 JSON
2. 任选 3 个 JSON，人工核对：表单字段数、表格列数、工具栏按钮数与页面实际一致（±1 容差）
3. 主选择器（`selector.primary`）中 `data-test` / `id` / `aria-label` 占比 ≥ 60%
4. 工具不修改任何业务数据（运行后 UAT 数据库 diff 为空——由测试人员旁证）
5. 全程日志覆盖：登录、每个路由进入、每个路由结束（含字段计数），无异常堆栈遗漏
6. 同一页面二次抓取时，剔除 `capturedAt` 等运行期元数据后，Schema 规范化内容一致
7. `--system wms` 与 `--system oms` 均需走各自登录、菜单发现和产物输出链路，不能共用错误的系统策略伪成功

---

## 10. 实现 Checklist（开发对照用）

- [ ] `core/config.py`：`load_env(system, env) → CrawlerConfig`
- [ ] `core/browser.py`：`launch_context(headless, timeout) → (browser, context, page)`
- [ ] `core/logging.py`：统一 logger，INFO 含业务主键
- [ ] `apps/wms/login.py`：`login(page, creds, login_wait_ms) → bool`
- [ ] `apps/wms/menu_walker.py`：`discover_routes(page, include, exclude, max_pages) → List[Route]`
- [ ] `apps/oms/login.py`：`login(page, creds, login_wait_ms) → bool`
- [ ] `apps/oms/menu_walker.py`：`discover_routes(page, include, exclude, max_pages) → List[Route]`
- [ ] `apps/tools/schema_extractor.py`：`extract(page, route) → PageSchema`
- [ ] `apps/tools/crawl_page_schema.py`：CLI 编排 + 错误兜底 + `_index.json`
- [ ] `tests/test_schema_extractor.py`：用本地 HTML fixture 跑通正常/边界/异常
- [ ] `docs/page_schema_crawler_design.md`：本文档
