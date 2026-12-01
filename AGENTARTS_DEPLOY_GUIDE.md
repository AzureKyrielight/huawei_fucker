# 赛博小镇（Helloagents-AI-Town）→ 华为云 AgentArts 全流程上云操作手册

> 本手册把 `Helloagents-AI-Town` 从本地 FastAPI + Godot 4 完整迁移到 **华为云智果（AgentArts）智能体运行时（西南-贵阳一 `cn-southwest-2`）**，跑通一次从 **代码改造 → ARM64 打包推 SWR → AgentArts 托管 → 云端接口验收 → Godot 4 实机直连华为云** 的完整闭环。

---

## 一、已为你改好的代码改动清单（直接可用）

1. **后端适配 AgentArts 运行时规范（`backend/`）**：
   - `main.py`：新增 `GET /ping`（就绪返回 `{"status": "Healthy"}`）与标准 `POST /invocations` 默认入口；保留原 `/chat`、`/npcs`、`/npcs/status` 等全部路由（配合 AgentArts **前缀匹配 `PREFIX_MATCH`**）；所有同步 LLM 调用放到 `asyncio.to_thread` 中防止阻塞 `/ping` 探针。
   - `config.py` / `agents.py` / `batch_generator.py`：默认监听 **8080** 端口；强制使用 `provider="custom"` 对接 **华为云 MaaS**（防止 MaaS API Key 含点号被误判为智谱）；默认关闭空闲 30s 定时刷 LLM（`ENABLE_BACKGROUND_REFRESH=false`）避免空转烧代金券。
   - `logger.py` / `Dockerfile`：容器内日志和 SQLite 记忆默认写入可写目录 `/tmp`；支持 ARM64 原生构建。
2. **双轨 ARM64 镜像推送脚本**：
   - `.github/workflows/build-push-swr.yml`：**GitHub Actions 免费原生 ARM64 Runner（`ubuntu-24.04-arm`）**，已内置 `DOCKER_BUILDKIT=0`（规避华为云 SWR 基础版不支持 OCI 格式）和 **非 `latest` 版本标签**（规避 AgentArts 镜像更新限制）。
   - `build_and_push_swr.ps1`：本地 Windows Docker Desktop 一键 `buildx --platform linux/arm64` 打包推送脚本（备用）。
3. **Godot 4 游戏客户端改造（`helloagents-ai-town/`）**：
   - `scripts/config.gd` + `scripts/api_client.gd`：支持通过 `cloud_config.cfg`（已在 `.gitignore` 中忽略，防密钥泄露）一键切换本地/华为云，自动拼接 `/invocations/<path>` 并携带必填请求头 `Authorization: Bearer <API_Key>` 与 `X-Hw-Agentarts-Session-Id`。
4. **一键联调测试脚本**：`test_cloud_api.py`。

---

## 二、上云全流程 5 步实操

### 第 1 步：在华为云准备好 3 样东西（均选「西南-贵阳一 / cn-southwest-2」）

1. **开通 AgentArts 与依赖云服务授权**
   - 打开 [AgentArts 控制台（西南-贵阳一）](https://console.huaweicloud.com/agentarts/?region=cn-southwest-2#/home/overview)
   - 进入 **管理中心 → 授权管理**，确认完成云服务一键授权。
2. **获取华为云 MaaS 大模型 API Key（使用你们的代金券/免费额度）**
   - 进入华为云 **西南-贵阳一** 的 **ModelArts Studio（MaaS）** 控制台：
     - 在 **模型推理 → 在线推理** 找到你想用的模型（例如 `DeepSeek-V4.1-Flash` 或 `GLM-5.3` 等，点「API调用」记下准确的 **`model` 字段值** 和 **`Base URL`**，通常为 `https://api.modelarts-maas.com/openai/v1`）。
     - 在 **管理与统计 → API Key 管理** 创建一个 API Key 并复制保存（后文称 `MAAS_API_KEY`）。
3. **在华为云 SWR（容器镜像服务）创建组织并获取登录凭证**
   - 打开华为云控制台 → 搜索 **容器镜像服务 SWR** → **左上角区域务必切到「西南-贵阳一」**！
   - 点击 **组织管理 → 创建组织**，新建一个全局唯一的组织名（如 `scu-aitown`，记为 `SWR_ORG`）。
   - 点击右上角 **登录指令 → 生成长期有效登录指令**（或临时登录指令，临时指令 24 小时有效，配 GitHub Actions 建议用长期指令）：
     - 你会看到形如：`docker login -u cn-southwest-2@XXXX -p YYYY swr.cn-southwest-2.myhuaweicloud.com`
     - 记下 `-u` 后面的 `SWR_USERNAME` 和 `-p` 后面的 `SWR_PASSWORD`。

---

### 第 2 步：构建 ARM64 镜像并推送到华为云 SWR（二选一）

#### 方式 A：GitHub Actions 免费原生 ARM64 打包（推荐，本机免开 Docker）
1. 在 GitHub 新建一个 **Public 公开仓库**（⚠️ `ubuntu-24.04-arm` 免费额度面向公开仓库；我们的 `.gitignore` 已经屏蔽了 `.env` 和 `cloud_config.cfg`，放心不会传密钥）。
2. 在 GitHub 仓库进入 **Settings → Secrets and variables → Actions → New repository secret**，添加 3 个 Secret：
   - `SWR_ORG`：你在 SWR 建的组织名（如 `scu-aitown`）
   - `SWR_USERNAME`：`docker login -u` 后面的用户名（形如 `cn-southwest-2@xxxx`）
   - `SWR_PASSWORD`：`docker login -p` 后面的密码
3. 在本地把 `d:\mylibrary\ict1\Helloagents-AI-Town` 初始化 git 并推送到该仓库：
   ```powershell
   cd d:\mylibrary\ict1\Helloagents-AI-Town
   git init
   git add .
   git commit -m "Adapt Helloagents-AI-Town for Huawei Cloud AgentArts"
   git branch -M main
   git remote add origin https://github.com/<你的用户名>/<你的仓库名>.git
   git push -u origin main
   ```
4. 去 GitHub 仓库的 **Actions** 页看进度：大约 1–2 分钟会自动完成 **ARM64 构建 → `/ping` 冒烟测试 → 推送 SWR**，在日志末尾复制完整镜像地址（形如 `swr.cn-southwest-2.myhuaweicloud.com/scu-aitown/helloagents-ai-town:v1.0.1`）。

#### 方式 B：用你电脑上已装好的 Docker Desktop 本地一键推送
1. 先打开桌面的 **Docker Desktop** 等待左下角变绿。
2. 在 PowerShell 粘贴 SWR 控制台复制的 `docker login ...` 命令登录成功。
3. 运行我为你写好的脚本（自动跨平台打 ARM64 + 关闭 OCI 格式）：
   ```powershell
   cd d:\mylibrary\ict1\Helloagents-AI-Town
   .\build_and_push_swr.ps1 -SwrOrg "<你的SWR组织名>" -Tag "v1.0.1"
   ```

---

### 第 3 步：在华为云 AgentArts 控制台部署智能体运行时

1. 打开 [AgentArts 控制台（西南-贵阳一）](https://console.huaweicloud.com/agentarts/?region=cn-southwest-2#/home/overview)，左侧菜单选择 **托管与运行 → 智能体运行时**。
2. 点击 **托管智能体**，按如下关键项填写（⚠️ **每一项都要核对，尤其是路由配置！**）：
   - **名称**：例如 `ai-town-mvp`（小写字母开头，只含小写字母/数字/中划线）
   - **来源方式**：选择 **镜像** → 选择刚才推到 SWR 的镜像（带非 `latest` 标签如 `:v1.0.1`）
   - **入站协议**：`HTTP`
   - **路由配置（高级配置里，极其重要！！）**：必须改为 **前缀匹配（PREFIX_MATCH）**！（否则 Godot 访问 `/invocations/chat`、`/invocations/npcs` 会被网关 404/403 拒绝！）
   - **入站身份认证**：选择 **API Key 认证**（对 Godot 最轻量，无需复杂 IAM 签名）
   - **出网网络配置**：选择 **公网访问**（这样容器内才能访问华为云 MaaS API）
   - **环境变量**（点击添加 3 条）：
     - `LLM_API_KEY` = `<你的华为云 MaaS API Key>`
     - `LLM_MODEL_ID` = `<你在 MaaS 看到的 model 值，如 deepseek-v4.1-flash>`
     - `LLM_BASE_URL` = `https://api.modelarts-maas.com/openai/v1`
3. 点击 **立即托管**，等待 1–2 分钟状态变为 **运行中**。
4. 进入该运行时的 **基本信息** 页面，复制两样东西：
   - **运行时接口 URL**：形如 `https://<网关域名>.cn-southwest-2.huaweicloud-agentarts.com/runtimes/ai-town-mvp/invocations`
   - **API Key**：点击页面中的 **URN** 即可查看/复制 API Key。

---

### 第 4 步：一键验收云端接口（先别急着开游戏，30 秒确认全通）

在本地终端运行我写好的测试脚本：
```powershell
cd d:\mylibrary\ict1\Helloagents-AI-Town
python test_cloud_api.py `
  --base-url "https://<网关域名>.cn-southwest-2.huaweicloud-agentarts.com/runtimes/ai-town-mvp/invocations" `
  --api-key "<你的运行时API_Key>" `
  --session-id "ai-town-demo-001"
```
看到 **`✅ 全部 4 项接口验收通过！`** 即代表：
- 华为云 AgentArts 托管运行时已活；
- 前缀匹配 `/chat`、`/npcs`、`/npcs/status` 全部打通；
- 容器内已成功调用华为云 MaaS 大模型返回真实 NPC 回复！

---

### 第 5 步：Godot 4 游戏客户端直连华为云！

1. 把 `helloagents-ai-town/cloud_config.cfg.example` 复制为同目录的 **`helloagents-ai-town/cloud_config.cfg`**。
2. 填入第 3 步拿到的 `base_url` 和 `api_key`，保存文件：
   ```ini
   [agentarts]
   use_cloud=true
   local_base_url="http://localhost:8080"
   base_url="https://<网关域名>.cn-southwest-2.huaweicloud-agentarts.com/runtimes/ai-town-mvp/invocations"
   api_key="<你的运行时API_Key>"
   session_id="ai-town-demo-001"
   ```
3. 用 Godot 4 打开 `helloagents-ai-town/project.godot` 直接运行游戏（**完全不需要在本地启动任何 Python 后端！**）：
   - 走到张三 / 李四 / 王五旁边按交互键聊天，所有回复、记忆和好感度计算都会直接由 **华为云 AgentArts 运行时 + MaaS 大模型** 驱动！
4. 切回 AgentArts 控制台 → **观测与优化 → 智能体观测**，就能看到刚刚游戏里每一次对话的 **全链路 Trace 与延迟指标**！
