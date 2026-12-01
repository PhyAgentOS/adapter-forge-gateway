# Forge Gateway

[English](README.md) | [简体中文](README_zh.md)

## 节点接口与接线

连接 Agent、Dora 调用方和 Tool 提供节点。在 profile 中开启 tools、接通每个 provider 的收发端口，再配置对外 Tool ID 对应的 operation。

| 运行入口 | 输入 | 输出 | 常见上游类型 | 常见下游类型 |
| --- | --- | --- | --- | --- |
| `python main.py --config …` | `tool_request`, `providers[].input_id`, `proprio_state`, `image/*`, `action`, `runtime_status`, `record_status`, `playback_status`, `tick` | `tool_response`, `providers[].output_id`, `policy_command` | 调用方 / 机器人 / 策略 | 调用方 / 策略 |

端口定义 · [config.example.yaml](config.example.yaml) · [main.py](main.py) · [dora_adapter.py](src/forge_gateway/adapters/dora_adapter.py) · [dora_runtime.py](src/forge_gateway/adapters/dora_runtime.py) · [tool_dora.py](src/forge_gateway/adapters/tool_dora.py) · [tool_controller.py](src/forge_gateway/controllers/tool_controller.py)

[FR3 虚拟机器人 Skill 中的集成接线](https://github.com/PhyAgentOS/adapter-franka-fr3/blob/764d8c71a597da6b7a695d7ccce03359ebffc985/examples/03_workflows/paos_move_arm_by_ee/skill/profiles/franka_fake/dataflow.yaml)

### Endpoint 注册与 Tool 映射

通过 `tools.providers` 接收注册并路由请求，在 `tools.specs` 中把 `tool_id` 绑定到 `endpoint_id`、`operation` 与 `implementation_id`。使用 `GET /tools` 查看注册后的目录。 [config.example.yaml](config.example.yaml) · [api.md](docs/api.md)

| 示例 profile 中的 Tool ID | Endpoint / operation | 映射来源 |
| --- | --- | --- |
| `motion.resolve_relative_pose` | `motion.relative_pose / resolve` | [adapter-franka-fr3 / gateway.yaml](https://github.com/PhyAgentOS/adapter-franka-fr3/blob/764d8c71a597da6b7a695d7ccce03359ebffc985/examples/03_workflows/paos_move_arm_by_ee/skill/profiles/franka_fake/gateway.yaml) |
| `motion.move_pose` | `motion.server / move_pose` | [adapter-franka-fr3 / gateway.yaml](https://github.com/PhyAgentOS/adapter-franka-fr3/blob/764d8c71a597da6b7a695d7ccce03359ebffc985/examples/03_workflows/paos_move_arm_by_ee/skill/profiles/franka_fake/gateway.yaml) |
| `gripper.set_opening` | `gripper.controller / set_opening` | [adapter-franka-fr3 / gateway.yaml](https://github.com/PhyAgentOS/adapter-franka-fr3/blob/764d8c71a597da6b7a695d7ccce03359ebffc985/examples/03_workflows/paos_move_arm_by_ee/skill/profiles/franka_fake/gateway.yaml) |

### 版本适用范围

| 分支 | 运行环境 | 对应版本源码 |
| --- | --- | --- |
| `master` | Forge 2.x | [pyproject.toml](pyproject.toml) · [接口实现](main.py) |
| `stable/1.x` | Forge 1.x | [pyproject.toml](https://github.com/PhyAgentOS/adapter-forge-gateway/blob/075fc0031c5dfc4a748cb74571106065deae75be/pyproject.toml) · [接口实现](https://github.com/PhyAgentOS/adapter-forge-gateway/blob/075fc0031c5dfc4a748cb74571106065deae75be/main.py) |
| `release/gateway-1.1.2` | Forge 1.x | [pyproject.toml](https://github.com/PhyAgentOS/adapter-forge-gateway/blob/341b3778d5aa526f1253df4dd6ebce18c2d21632/pyproject.toml) · [接口实现](https://github.com/PhyAgentOS/adapter-forge-gateway/blob/341b3778d5aa526f1253df4dd6ebce18c2d21632/main.py) |

默认分支将 SSE 轮询与保活分开调度；release 分支保留 1.1.2 发布快照。

## BREAKING CHANGE：Forge 2.x / Dora 1.x 迁移

本次从 Forge 1.x / Dora 0.4.x 升级需要协同部署。节点对接前必须对齐 Forge 包、Dora CLI/coordinator/daemon、本节点及上下游节点的版本；不支持在 Forge 1.x 部署中只替换单个节点。可执行产物也需要使用匹配环境重新构建和部署。仍使用旧技术栈的部署请保留在 `stable/1.x`。

本轮验证的 Python 基线为 `forge-msgs==2.1.0`、`Pillow==13.0.0`、`forge-common==2.1.0`、按需使用的 `forge-robot` / `forge-policy` / `forge-kinematics` / `forge-tool` 为 `2.0.0`，以及 `dora-rs==1.0.1`。同时遵守本仓库的 Python 和 SDK 平台要求。Forge 各包族独立发布，无需强行使用同一个版本号。Rust 节点继续使用已发布的 `forge_msgs` crate `2.0.0` 和 Dora `1.0.1`；Python Msgs `2.1.0` 不要求升级到尚未发布的 Rust `2.1.0`。消息命名空间 `forge_msgs.v1` 保持不变。

这里的 breaking change 指旧技术栈的部署迁移，不代表真机、真实模型或长时间运行已完成验收。实际测试和未完成项见[本轮验证报告](migration/msgs-2.1.0-report.json)。

`gateway` 是统一的运行时入口，提供本地 HTTP 控制 API、runtime readiness/start gate，以及状态/图像 WebSocket。

本项目是 Forge Gateway 的独立开源仓库，由 Forge Runtime 中的 Gateway
节点演进而来。完整接口说明见本项目的 [Gateway API 文档](docs/api.md)，
安全部署边界见 [SECURITY.md](SECURITY.md)，发布检查记录见
[OPEN_SOURCE_AUDIT.md](OPEN_SOURCE_AUDIT.md)。

> [!WARNING]
> Gateway 的控制接口不内置身份认证或 TLS。默认仅监听 `127.0.0.1`；
> 如需远程访问，必须放在可信网络和经过认证的加密反向代理之后。连接真机前，
> 还必须独立验证急停、工作区隔离和设备安全限制。

## Node、Endpoint 与 Tool API

| 项目 | 当前实现 |
| --- | --- |
| 生产 Node | 1：`gateway`；源码入口 `main.py`，打包入口 `dist/gateway`；无独立 console script |
| Tool 支持 | Gateway caller-visible discovery、ToolSpec、provider lease/路由及 Query/Action/Session 调用 |
| 自有业务 Endpoint 数 | 0；Gateway 不实现 motion/gripper/benchmark 等业务 provider |
| 路由 Endpoint / operation 数 | 由 `tools.providers` 配置、provider descriptor 和当前 lease 决定，没有仓库固定值 |
| Gateway Tool 数 | 由 `tools.specs` 定义；可用性还取决于 provider 注册与 readiness，不能按 Node 或 Endpoint 数推算 |
| 直接 HTTP Tool API | 10 个 Tool/Invocation 路由模板，见下表；不含其他 runtime/record/playback/WebSocket 接口 |

| 方法 | 路由模板 | 用途 |
| --- | --- | --- |
| GET | `/tools` | Tool 目录/发现 |
| GET | `/tools/{tool_id}` | ToolSpec |
| GET | `/tools/{tool_id}/context` | readiness 和 frame context |
| POST | `/tools/{tool_id}:invoke` | Action 或 Session 创建调用 |
| POST | `/tools/{endpoint_id}/{operation}:invoke` | Query 调用 |
| GET | `/invocations/{invocation_id}` | 状态 |
| GET | `/invocations/{invocation_id}/result` | 结果 |
| POST | `/invocations/{invocation_id}/cancel` | Action 取消 |
| POST | `/invocations/{invocation_id}/stop` | Session 停止 |
| GET | `/invocations/{invocation_id}/events` | SSE 事件 |

例如 robot-control-sim 的路由链为：
`sim.set_gripper_opening -> gripper.controller / set_opening -> gripper_action_policy`。
ToolSpec 选择业务操作，provider route 决定 Dora 通道；Node ID、Endpoint ID 与 Tool ID 是不同身份。

当前源码支持 Query、Action、Session；Session start/stop/status/result 与 Action cancel 分别处理。
这不证明某个历史 Release 或 Skill 锁定的二进制具备同等能力。核对部署版本后再使用对应接口。
HTTP `GET /invocations/{id}/result` 对已保留的 result（包括 `unknown`）返回 `200`，且不会发起 provider lookup；尚无 retained result 时返回 `202` 并尝试一次有界 refresh，抑制该 refresh 抛出的 `RuntimeError`。Dora/Tool caller 的 result 路径（仅 `tool.result.request`）是另一条路径：已保留的非 unknown terminal 结果（`completed`/`failed`/`cancelled`/`stopped`）直接构造 instance-less `tool.result.response` 返回；`tool.status.request` 不使用该缓存直出，仍会发起或挂接 provider status lookup。对 result 与 status 两类在途 exchange，无等待者的自动 refresh 在途时，第一个 caller 先预留一个响应槽位并挂接该 exchange，复用唯一的 provider lookup；再来的并发等待者收到可重试的 `FORGE_TOOL_GATEWAY_BUSY`；`unknown` 仍需 provider 对账；outbound 有界邮箱绝对无容量时抛出 `ToolGatewayMailboxFull`，不会伪造 BUSY。该邮箱错误不是 HTTP 状态码。
实现：[HTTP routes](src/forge_gateway/controllers/tool_controller.py)、
[Tool service](src/forge_gateway/services/tool_gateway_service.py)、
[Session lifecycle tests](tests/test_tool_session.py)。

兼容性：当前依赖声明为 `dora-rs>=1.0.1,<2`、`forge-msgs>=2.0.0,<3`、`forge-common>=2.1.0,<3`；以 [pyproject.toml](pyproject.toml) 与 [uv.lock](uv.lock) 为准。 Tool 协议实现来自正式 `forge-tool[dora]` 分发包。 这些声明不构成跨版本互操作保证；使用制品时还需核对 build revision 和 Skill lock。

后续修改 Node 入口、Endpoint 或 Tool API 时，请同步更新本节及对应配置/契约，遵循 [Node README 规范](https://github.com/PhyAgentOS/forge/blob/master/CONTRIBUTING.md#node-readme-contract)。

## 独立开发

项目固定使用 Python `3.12`，依赖与开发/构建工具均由 `uv` 管理。

同步全部依赖组：

```bash
uv sync --frozen --all-groups
```

运行测试：

```bash
uv run pytest -q
```

从源码启动并检查帮助信息：

```bash
uv run python main.py --config config.example.yaml
uv run python main.py --help
uv run python main.py --version
```

这是一个直接从 checkout 运行的节点项目，不构建或发布 wheel/sdist，也不安装 console script。`pyproject.toml` 和 `uv.lock` 仅用于管理 Python 与依赖；根目录的 `main.py` 是节点入口，`config.py` 保留历史源码导入兼容。依赖通过公开索引锁定；尚未独立发布的 Apache-2.0 `forge-tool` 协议实现随源码仓库提供，以保证公开 checkout 可复现运行。普通 `pip install .` 不属于受支持的部署路径。

构建独立可执行文件：

```bash
./scripts/build_pyinstaller.sh
```

构建脚本使用临时 `.venv_build` 环境，将产物写入 `dist/gateway`，并在完成后执行 `dist/gateway --help` 与 `dist/gateway --version` 验证入口和版本。

## 应用生命周期

`GatewayApplication` 统一管理 Runtime、Dora reader、launcher watcher 和 Uvicorn：

- Dora Node/runner 在 HTTP 端口开放前完成初始化。
- Uvicorn 必须完成端口绑定 handshake；端口占用或后台线程提前退出会触发启动回滚。
- `SIGINT`、`SIGTERM`、launcher 消失和 `/runtime/stop` 都进入同一 shutdown 路径。
- shutdown 首先关闭 command/image admission，再停止 HTTP/Dora ingress，最后执行 Runtime close barrier。
- cleanup 会尝试所有已获取的组件；超时或异常通过结构化结果返回，未完成的 close 可以重试。

线程 join 使用统一的 application budget；Runtime 自身仍使用独立的 dispatch/image cleanup budget。如果底层 Dora iterator 永久阻塞，Gateway 会报告 shutdown incomplete 并以非零状态退出，而不会把它误报为正常关闭。

## 配置

```yaml
host: 127.0.0.1
port: 9001
joint_order: [joint1, joint2, joint3, joint4, joint5, joint6, gripper]
image_input_ids:
  - image/wrist
  - image/top
state_broadcast_hz: 50
image_broadcast_hz: 24
ws_send_timeout_sec: 1.0
jpeg_quality: 85
policy_id: default
command_queue_capacity: 256
readiness:
  require_proprio_state: true
  require_images: true
  require_state_client: false
  require_image_client: false
  proprio_stale_after_sec: 2.0  # 设为 null 可显式使用旧的 presence-only 行为
  image_stale_after_sec: 2.0

tools:
  enabled: false
  lease_ttl_ms: 15000
  invoke_timeout_ms: 5000  # 所有 caller timeout 的最大值
  request_input_id: tool_request
  response_output_id: tool_response
  providers: []
  # providers:
  #   - endpoint_id: vision.yolo
  #     input_id: yolo/to_gateway
  #     output_id: gateway/to_yolo
```

Gateway 对配置执行严格校验：未知或重复的 YAML key、字符串形式的布尔值、非有限数值、空/重复 input ID 都会直接报错。旧的 `broadcast_hz` alias 仍可单独使用，但不能与 `state_broadcast_hz` 同时配置。

当 `readiness.require_images: true` 时，`image_input_ids` 不能为空，否则 readiness 会报告缺少 `image_input_ids`。本体状态必须携带 position、velocity 或 effort 数值，并至少匹配一个 `joint_order` 中的 joint；partial joint state 仍受支持。

`tools.enabled: true` 时，Gateway 可以作为 Tool-only Dora 节点启动，不要求 `joint_order`。Gateway 是唯一 caller-visible discovery/routing authority：provider 共享输入接受 management、invoke/status/result/control response、`tool.event` 和 `tool.error`；共享输出发送 registry response 及 pinned Tool request。

Directory 对每个 `endpoint_id` 维护一个带 monotonic lease 的 current instance，并允许 Query/Action/Session descriptor。Query 同步行为保持不变。配置 `tools.specs` 后，Action 使用独立有界 invocation store：Gateway 生成 invocation/attempt、pin provider instance，并路由 invoke/status/result/control/event。terminal result 与事件按配置保留；lease expiry/provider replacement 的不确定结果记为 `unknown`。deadline 不等于 stop，cancel accepted 也不等于 cancelled。Session 使用 start/stop/status/result，运行期不受 Action deadline 限制，但握手有界且 provider lease 仍有效。Gateway 不实现自动 retry、通用 dedup、PAOS 或 Skill Runtime。

启动：

```bash
uv run python main.py --config gateway.yaml
```

## 数据采集面板

启动 dataflow 后打开 <http://127.0.0.1:9001>（端口以配置为准）。Gateway 内置的零构建依赖 Web 面板提供：

- 多路实时相机与 readiness / 连接状态；
- 关节实测值、动作指令和 recorder 统计；
- 带唯一输出路径与采集元数据的开始录制；
- 停止并保留、丢弃当前 session、场景复位。

页面与 API 同源，不需要单独启动前端服务。默认仅监听 `127.0.0.1`；如果改为 `0.0.0.0`，同一网络中的客户端也能调用控制 API，部署时应自行增加可信网络隔离或认证代理。

## HTTP API

- `POST /record/control`，body: `{"action":"START|STOP|DISCARD","output_path":"optional.mcap","metadata":"optional object"}`
- `POST /record/set_root`，body: `{"root":"..."}`
- `GET /record/status`
- `POST /playback/control`，body: `{"action":"START|PAUSE|RESUME|RESET","mcap_path":"optional.mcap"}`
- `GET /playback/status`
- `POST /runtime/reset_scene`：发送 `reset_scene` runtime 命令，用于仿真场景复位；不同于 playback 的 `RESET`
- `POST /runtime/stop`
- `GET /tools`：列出当前 active Tool descriptor；不暴露 provider instance、route 或 monotonic lease 时间。
- `GET /tools/{tool_id}`、`GET /tools/{tool_id}/context`：读取 ToolSpec 与 readiness/frame context。
- `POST /tools/{tool_id}:invoke`：创建 Action 或 Session invocation，返回 `202`。
- `POST /tools/{endpoint_id}/{operation}:invoke`：调用 Query Tool，body: `{"arguments":{},"caller_id":"optional","timeout_ms":5000}`；`timeout_ms` 可省略，否则必须在 `1..tools.invoke_timeout_ms`；使用与 Dora caller 相同的 Tool Gateway service。
- `GET /invocations/{id}`、`GET /invocations/{id}/result`、`POST /invocations/{id}/cancel`、`POST /invocations/{id}/stop`、`GET /invocations/{id}/events`：调用状态、结果、Action 取消、Session 停止和 SSE。

- `POST /policy/command`：直接发送 `PolicyCommand`，body: `{"command":"...","inputs":{}}`
- `GET /runtime/status`：返回状态快照与 readiness
- `POST /runtime/start`：仅在 readiness 满足时发送默认 `start` 命令，可用 body 覆盖 `command` 和 `inputs`

## WebSocket

- `/ws/state`：按 `state_broadcast_hz` 推送轻量 JSON 状态，包括 `proprio_state`、`action`、运行状态与 readiness。
- `/ws/images`：按 `image_broadcast_hz` 推送每路图像的增量消息。压缩图像会直接 base64 转发；原始 `Image` 会编码为 JPEG。
- `ws_send_timeout_sec`：单次 WebSocket 发送超时时间。连接写入停滞超过该时间会被 gateway 主动断开，避免阻塞后续广播。

图像消息包含：

```json
{
  "type": "image",
  "id": "image/wrist",
  "seq": 1,
  "timestamp": 1710000000.0,
  "format": "jpeg",
  "content_type": "image/jpeg",
  "data": "...base64..."
}
```

## Dora 输入输出

输入：

- `tick`
- `proprio_state`
- `action`
- `runtime_status`
- `record_status`
- `playback_status`
- 配置中的 `image_input_ids`
- `tools.request_input_id`：public caller 的 logical `tool.invoke.request`
- `tools.providers[*].input_id`：provider 的 register/unregister/invoke.response/tool.error 共享输入

输出：

- `policy_command`
- `tools.response_output_id`：public caller 的 correlated invoke.response/tool.error
- `tools.providers[*].output_id`：发给 provider 的 registry.response/invoke.request 共享输出

所有 provider/caller Tool 输入使用同一个有界有序 FIFO，不参与图像/状态的 latest-value coalescing；FIFO 满时 Gateway 显式失败，不静默丢失 registration、invoke response 或 error。Tool outbound mailbox 同样有界：management 在 Directory mutation 前保留 ACK capacity，Dora invocation 在 admission 时保留 terminal response capacity；只剩一个 slot 时返回 immediate busy error，没有 slot 时不改变状态。HTTP 与 Dora pending invocation 总数也由同一个 service `outbound_capacity` 限制；达到上限时新 invocation 返回 `FORGE_TOOL_GATEWAY_BUSY` 且不创建 pending state，已被 lifecycle claim 的 provider request 仍计入该上限。register/unregister 的 Directory effect 保留 reader `received_at` 语义；Query deadline 从 lifecycle `processed_at` 开始，并要求 provider response 在 deadline 前完成 lifecycle processing，deadline 前进入 reader FIFO 但尚未处理的 response 不会延长 deadline。

provider invoke 的 dispatch linearization point 是 lifecycle 在 `ToolGatewayService` lock 下从 mailbox claim request，并同步标记 `dispatch_claimed`。timeout/cancel/close 在 claim 前发生时，该 request 会失效且不会调用 Dora `send_output`；claim 后 Dora send 仍在 lock 外执行，因此可能继续发给 provider。所有异步 terminal completion 在 service lock 下统一仲裁：其 monotonic observation 达到或超过 pending deadline 时必须返回 `FORGE_TOOL_INVOKE_TIMEOUT`（HTTP `504`），而不是更晚发生的 provider、transport、caller-cancelled 或 closing 结果；deadline 前已完成线性化的结果保持不变。pending 已结束后的合法 provider response/error 视为 late/duplicate 并静默丢弃。该有限的 claim-after-effect 只适用于无 Gateway retry/cancel 协议的 Query，不适用于 Action 或 Session。每次 lifecycle drain 有固定上限，shutdown 会在 lifecycle thread 做一次最终 bounded caller-response drain。HTTP handler 的独立 monotonic wait 是 hard upper bound；它与 lifecycle sweep 共享同一个原子 cancellation/completion path。

## 开源与许可证

本仓库自有代码、配置、静态资源和文档采用
[Apache License 2.0](LICENSE)。运行时依赖不随源码仓库分发，并保留各自的
许可证；详见 [NOTICE](NOTICE) 和
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)。发布独立可执行文件前，
需要对 PyInstaller 产物中的完整依赖集合另行执行许可证审查。

## Forge 2.x 迁移

本分支准备节点版本 `2.0.0`，适配 Dora 1.x，迁移验证锁定 Dora `1.0.1`。使用正式 Forge 2.x 分发包；Common 至少为 `2.1.0`。此次更新包括依赖锁文件与各独立可执行入口。

每轮报告必须列出仓库、改动和测试证据，包括各节点的 `dora run` 记录，以及包含 `adapter-forge-gateway` 的串联测试。缺少硬件或模型的验收项保持待验证。源码 PR 不等于正式发布；整体验收通过后再同步 GitLab。

## 运行验证

安装匹配的 `dora-rs-cli==1.0.1` 后执行：

```bash
uv run --frozen python tests/integration/run_dora_smoke.py --mode single
uv run --frozen python tests/integration/run_dora_smoke.py --mode chain
```

`build/forge2-acceptance/` 保存生成的 YAML、实际 `dora run` 命令、依赖版本、运行日志、HTTP 健康检查、WebSocket 状态／图像断言及退出码。串联使用合成 JPEG 彩色、原始 float32 深度和关节状态；Gateway 实际接收消息并通过 HTTP/WebSocket 提供被检查的数据。本测试不替代真机或持续运行验收。

## 分版本发布

**发布规则（强制）：** 合并版本/锁文件修改 → 在已审查提交上创建 annotated 版本标签 → 从该标签精确构建 → 校验产物 → 发布。禁止使用移动分支、未打标签的提交构建 Release，禁止覆盖已发布标签。

| 维护线 | 源码 | 节点/包版本 | 运行时 |
| --- | --- | --- | --- |
| Forge 1.x | `stable/1.x` | `1.x`，标签 `v1.X.Y` | Forge 1.x / Dora 0.4.x |
| Forge 2.x | `master` | `2.x`，标签 `v2.X.Y` | Forge 2.x / Dora 1.x |

**旧版版本号统一：** `stable/1.x` 原为 0.x 的节点以 **1.0.0** 发布，保留 Forge 1.x / Dora 0.4.x 依赖与运行行为。已有 1.x 版本保留。节点/包主版本与 Forge 兼容线一致，不再接受 0.x 发布标签。

两条线均从 `master` 运行 **Build versioned release**。先将版本和锁文件修改通过 PR 合并至对应源码分支，再在已审查提交上创建未占用的 **annotated** 标签，标签必须匹配包元数据。禁止移动已有标签或复用已发布版本。工作流使用自身已审查的发布工具与精确标签源码，旧标签无需包含新发布脚本。

```bash
# 替换为已存在、已审查、未发布且与源码元数据一致的标签。
TAG=v1.X.Y
gh workflow run release.yml --ref master -f release_line=1.x -f tag="$TAG"
TAG=v2.X.Y
gh workflow run release.yml --ref master -f release_line=2.x -f tag="$TAG"
```

流水线校验标签类型、源码提交、分支归属、源码版本及锁定的 Forge/Dora 兼容性；构建源码归档及项目支持的 wheel/sdist，检查 Python 分发元数据与 SHA-256，并创建或附加至 **GitHub Release 草稿**。不覆盖已发布 Release 或产物；发布前检查全部构建结果与验收依据。该流程不发布节点包至 PyPI。

设置 `build_binaries=true` 复用已有 Ubuntu 20.04 二进制工作流，保留原架构、CLI 和归档校验。也可直接运行 `build-ubuntu20.yml`，传入 `ref`、`version`、`release_line`；`ref` 必须为 annotated 标签，不能为移动分支。仅在所有选定任务通过后附加二进制产物。

源码归档保留标签中的文件；外部 SDK/submodule、模型下载与现场配置仍是独立前置条件。依赖或 SDK 构建失败不能视为发布验收通过。构建成功不代表单节点或串联 `dora run`、真机、真实模型、长稳态或回滚验收通过；每条验收链必须包含相同兼容线的 `adapter-forge-gateway`。Forge 2.x 属于 **breaking change**，整个部署的 Forge 库、节点版本与 Dora 必须对齐；1.x 保留在维护分支。
