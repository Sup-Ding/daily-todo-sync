# 每日待办 · 桌面纸片 + 手机勾选 + 自己的私有 Git 仓库

把桌面待办软件 [PaperTodo](https://github.com/snownico0722/PaperTodo) 的待办数据，自动同步到你自己的 Git 仓库，再通过一个 `tasks.md` 让手机也能勾选。

> 一键配置目前**只适配 CNB**（脚本自动把凭据写进 cnb.cool）。想用 GitHub / Gitee，需要你自己先把 Personal Access Token 存进 git 凭据管理器，其余步骤一样。

**数据全程只存在你自己的私有仓库里**，没有服务器、没有账号、没有第三方中转。

```
 PaperTodo (电脑桌面)
        │  勾选 / 编辑
        ▼
    data.json ──┬── bridge.py ──► tasks.md
        ▲       │      ▲             │
        │       │      └─────────────┘
        │       │       双向转换
        │       ▼
        │   每 15 分钟 git push/pull
        │       │
        │       ▼
        └──  你的私有仓库 (CNB / GitHub / Gitee)
                │
                ▼
          手机 Git 客户端 → tasks.md 勾选
```

## 你需要准备什么

| 项目 | 说明 |
|---|---|
| Windows 10 / 11 | 脚本依赖 `cmd` 与任务计划程序 |
| [PaperTodo](https://github.com/snownico0722/PaperTodo/releases) | 桌面待办本体，下载 self-contained 版解压到固定目录 |
| [Git for Windows](https://git-scm.com/download/win) | 提供同步能力 |
| [Python 3](https://www.python.org/downloads/windows/) | 桥接脚本用，纯标准库，无需 `pip install`。**安装时勾选 "Add python.exe to PATH"** |
| 一个私有 Git 仓库 | 一键配置只支持 [CNB](https://cnb.cool)；GitHub / Gitee 需自行配置凭据 |

> 本仓库**不包含** PaperTodo 程序本体。它由第三方作者开发，请到其官方 Release 页下载；本项目只调用它提供的本地 MCP 接口。

## 安装（约 5 分钟，全程双击，不敲命令）

### 1. 建私有仓库

CNB 为例：https://cnb.cool 微信扫码登录 → 新建仓库 → 可见性选 **私有** → 仓库名 `daily-todo`。

### 2. 建访问令牌

CNB：个人设置 → 访问令牌 → 新建。**只授权 `你的用户名/daily-todo` 这一个仓库的读写**，到期时间选长一点。

生成后复制那串字符——这就是「访问令牌 / token」，**不是登录密码，也不是仓库地址**。

### 3. 运行 setup.bat

1. 把本项目解压到 PaperTodo 所在目录（例如 `D:\daily-todo`），保证 `setup.bat` 与 `PaperTodo*.exe`、`data.json` 在同一层
2. **先双击运行一次 PaperTodo**，让它生成 `data.json`，然后退出
3. 双击 `setup.bat`，按提示输入 4 项：

   | 提示 | 填什么 |
   |---|---|
   | 仓库完整地址 | `https://cnb.cool/你的用户名/daily-todo` |
   | git 用户名 | 固定 `cnb`，直接回车（CNB 的规定，不是你的账号名） |
   | 访问令牌 | 第 2 步复制的那串 |
   | PaperTodo 所在目录 | `D:\daily-todo`，即上一步解压的位置 |

4. 看到「配置完成！」即成功。脚本会自动：存凭据 → 初始化仓库 → 首次上传 → 生成 `sync-todo.bat` → 注册每 15 分钟的定时任务 → 复制 `verify.bat`

> 提示「定时任务注册失败」= 权限不足。右键 `setup.bat` → 以管理员身份运行，重做一次。

## 日常使用

- PaperTodo 纸片常驻桌面，直接勾选、编辑、拖拽排序
- 改动写入 `data.json`，系统每 15 分钟自动 push 到你的私有仓库，并拉取手机端的改动
- 想立即同步：双击 `sync-todo.bat`
- 换电脑：clone 仓库，把 `data.json` 放回 PaperTodo 目录即可

## 手机端

同步链路：手机勾 `tasks.md` → 手机 Git 客户端推送 → 电脑拉取 → `bridge.py` 通过 MCP 写入运行中的 PaperTodo → 重新生成 `tasks.md` 推回。

### 电脑端前置（必做一次）

PaperTodo → 设置 → 工作区与数据 → MCP 本地接口 → **启用 MCP，并勾选「写入」「删除」**。不做这一步，手机勾选永远写不进纸片。

### 安卓：GitSync + Markor

1. GitSync 只有安卓版（开源 GPL-3.0），从 https://github.com/ViscousPot/GitSync/releases/latest 下 `app-arm64-v8a-release-signed.apk`，允许「未知来源」安装
2. 克隆你的仓库：认证选 HTTPS，用户名 `cnb`，密码填访问令牌；本地目录 `Documents/daily-todo`，开定时同步
3. Markor（https://github.com/gsantner/markor/releases/latest 或 F-Droid）设笔记本目录为 `Documents/daily-todo`，打开 `tasks.md` 点选
4. 勾完回 GitSync 同步一次（或等定时同步）

### iPhone

没有 iOS 版 GitSync，搜到同名的都是别的 App。两条路：

- **可写**：Working Copy + TaskForge，需要一次性买 Working Copy Pro（¥168），不买则只能拉不能推
- **只读**：免费的 Scriptable 小组件，把 `tasks.md` 渲染到主屏，只能看不能勾

> CNB 提供只读文件接口 `https://api.cnb.cool/{owner}/{repo}/-/git/contents/{path}?ref=main`，请求头需同时带 `Authorization: Bearer <token>` 与 **`Accept: application/json`**，否则返回 406。

## 同步规则

| 情况 | 结果 |
|---|---|
| 两端改了同一条 | **手机改动优先**，不保留两份 |
| 手机上改任务文字 | 按「删旧 + 增新」处理 |
| 手机上删掉一行 | 电脑端对应任务也会删除 |
| `tasks.md` 被清空 | 拒绝执行删除，防止误清空 |
| 手机新增任务 | 追加到电脑的待办纸片末尾 |

## 出问题怎么查

**先读日志，不要猜**：打开电脑 PaperTodo 目录下的 `bridge-log.txt`，看最后几行。

| 日志里看到 | 含义 | 怎么修 |
|---|---|---|
| `同步完成：tasks.md N 条，电脑 N 条` | 正常 | — |
| `git pull 失败（网络断开或令牌失效）` | 连不上仓库 | 查网络；令牌过期就重跑 setup.bat |
| `git push 失败（网络断开或令牌无写权限）` | 推不上去 | 令牌缺写权限，重新生成并勾读写 |
| `MCP 应用失败` / `MCP interface is disabled` | PaperTodo 拒绝写入 | 设置里启用 MCP，勾选写入与删除 |
| `data.json 不存在，跳过同步` | 目录不对 | 确认 `data.json` 与 `bridge.py` 同目录 |
| `tasks.md 为空但电脑有待办，拒绝清空` | 保护机制 | 检查 `tasks.md` 是否被误清空 |
| `找不到 PaperTodo.exe` | 程序不在目录 | 把 exe 放回目录，或设环境变量 `BRIDGE_PAPERTODO_EXE` |

检查连通性：双击 `verify.bat`

- 「连接正常，凭据有效」= 令牌和仓库都没问题
- 「连接失败」= 网络、令牌过期、或令牌没授权这个仓库

检查定时任务是否在跑：`Win+R` → `taskschd.msc` → 任务计划程序库 → 「每日待办同步」→ 看「上次运行时间」和「上次运行结果」，`0x0` 为成功。

分段定位：

| 现象 | 断在哪 |
|---|---|
| 手机勾了，仓库 `tasks.md` 没变 | 手机 → 仓库（手机端手动同步；查手机网络/令牌） |
| 仓库变了，电脑 `tasks.md` 没变 | 仓库 → 电脑（双击 `sync-todo.bat`） |
| 电脑 `tasks.md` 变了，纸片没变 | 文件 → 程序（PaperTodo 是否在跑、MCP 是否开） |
| 纸片变了，仓库没变 | 程序 → 仓库（双击同步；看 push 报错） |

常见误判：

- **等 15 分钟没变化就以为坏了**：任务计划最小间隔就是 15 分钟，急的话双击 `sync-todo.bat`
- **只看仓库文件时间**：Git 提交时间与文件更新时间不是一回事，看 commit 记录更准
- **任务计划显示「就绪」≠ 在跑**：要看「上次运行时间」

## 已知限制

- 手机改动要生效，电脑端必须开着 PaperTodo 并已启用 MCP 写入/删除权限
- Markor 没有原生到期提醒，提醒以电脑 PaperTodo 为主
- 冲突策略是「手机优先」，不适合多人同时编辑同一份清单
- 只支持 Windows；脚本用 `cmd` + 任务计划，macOS/Linux 需自行改写调度部分
- `bridge.py` 依赖 PaperTodo 的 `--mcp` 本地接口，PaperTodo 大版本升级后接口若变动需同步调整

## 文件说明

| 文件 | 作用 |
|---|---|
| `setup.bat` | 一键配置（存凭据、init、首次上传、建定时任务） |
| `sync-todo.bat` | 同步脚本，由 setup 生成到你的目录，每 15 分钟跑一次 |
| `bridge.py` | `data.json` ↔ `tasks.md` 双向桥接，经 MCP 写回运行中的 PaperTodo |
| `verify.bat` | 双击检查令牌与仓库连通性 |
| `gitignore.template` | 数据仓库的 `.gitignore`（白名单，只让数据文件进仓库），setup 会复制为 `.gitignore` |

## 安全说明

- 访问令牌写入 **Windows 凭据管理器**，不进仓库；setup 过程中会短暂生成一个临时文件，写完后立即删除
- 令牌只用于 `git push`/`git pull`，脚本不会把它发到任何地方
- 建议给手机单独建一个只读或仅限单仓库的令牌，丢了只吊销那一个
- 仓库务必设为**私有**：里面是你的日程与待办
- 脚本只读写自己目录下的 `data.json` / `tasks.md` / 日志，不改系统设置（除了注册一条定时任务）

## 第三方与许可

- 本项目代码：MIT，见 [LICENSE](LICENSE)
- [PaperTodo](https://github.com/snownico0722/PaperTodo)：版权归其作者，本项目不分发其程序，仅调用本地 MCP 接口
- [GitSync](https://github.com/ViscousPot/GitSync)：GPL-3.0
- [Markor](https://github.com/gsantner/markor)：Apache-2.0
- 与上述项目均无隶属关系，遇到问题请先在本项目提 issue，确认是上游问题再去对应仓库

## 已知未完成

- iPhone 写入方案（Working Copy + TaskForge）未实测，仅按官方文档整理
- macOS / Linux 调度脚本未提供
