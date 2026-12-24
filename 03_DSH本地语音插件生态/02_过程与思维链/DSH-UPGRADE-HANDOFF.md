# DSH Desktop 升级交接说明（0.6.3 → 0.9.0）

> 生成时间：2026-09-20
> 目标机器：macOS 15.7.9 (BuildVersion 24G830)，Intel x86_64
> 本文件由前一个 agent 编写。**下载与校验已完成，你只需要做安装与验证。**

---

## 一、你的任务（一句话）

把 `/Applications/DSH Desktop.app` 从 **0.6.3** 替换为已下载并校验好的 **0.9.0**，然后验证升级成功、用户数据未丢失。

---

## 二、已经替你做完的事（不要重复做）

| 步骤 | 状态 | 证据 |
|---|---|---|
| 确认最新版本 | ✅ v0.9.0（正式版） | GitHub release tag `v0.9.0`，非 prerelease |
| 确认正确架构 | ✅ x86_64 | `uname -m` = x86_64 → 必须用 **x64** 包，不是 arm64 |
| 找到官方更新源 | ✅ | `https://dshdesktop.com/updates/latest/` |
| 下载安装包 | ✅ 219,797,504 字节 | 与前一个 agent 的字节数完全一致 |
| SHA-512 校验 | ✅ **完全匹配** | 见下方第四节 |
| ZIP 完整性 | ✅ `unzip -t` → No errors detected | 18,398 个文件 |
| 解压并验证版本 | ✅ 0.9.0 | `CFBundleShortVersionString` = 0.9.0 |
| 验证架构匹配 | ✅ x86_64 | Mach-O 64-bit executable x86_64 |
| 验证签名/公证 | ✅ **已公证** | Notarized Developer ID |
| 暂存 app bundle | ✅ 已放入工作区 | 见第三节 |

### 关键发现：网络必须走代理

前一个 agent 第一次直连下载**失败了 75 秒后超时**（`curl: (28) Failed to connect to github.com port 443`），因为这台机器配置了**系统代理但 curl 默认不走**：

```
HTTPProxy  : 127.0.0.1:29758   (HTTPEnable 1)
HTTPSProxy : 127.0.0.1:29758   (HTTPSEnable 1)
SOCKSProxy : 127.0.0.1:29757   (SOCKSEnable 1)
```

**你下载任何东西都必须加 `-x http://127.0.0.1:29758`**，否则会超时。已验证代理端口是开的、可用。

---

## 三、工作区现有文件（可直接使用）

工作目录：`~/Downloads`

```
~/Downloads/
├── dsh-desktop-mac-x64.zip          # 219,797,504 字节，已校验，原始安装包
├── DSH-0.9.0-staged/
│   └── DSH Desktop.app              # 已解压好的 0.9.0 app（582M），可直接安装
└── DSH-UPGRADE-HANDOFF.md           # 本文件
```

**推荐直接用 `DSH-0.9.0-staged/DSH Desktop.app`**，省去解压步骤。它是用 `ditto` 从 zip 解出的（保留了签名和扩展属性）。

---

## 四、校验数据（用于复核）

**SHA-512（base64），来自官方 feed `https://dshdesktop.com/updates/latest/latest-mac.yml`：**

```
预期: AXQZvZ0bux3dqgPTM7GN2YusBXKSh9nJDID8pyBWvHrKl6A9XRxj2NA3Pwf01lW4lrn9RwuZ7a5np6p+4lUbkw==
实际: AXQZvZ0bux3dqgPTM7GN2YusBXKSh9nJDID8pyBWvHrKl6A9XRxj2NA3Pwf01lW4lrn9RwuZ7a5np6p+4lUbkw==
```

复核命令：

```bash
cd ~/Downloads
openssl dgst -sha512 -binary dsh-desktop-mac-x64.zip | openssl base64 -A
stat -f "%z bytes" dsh-desktop-mac-x64.zip    # 应为 219797504
```

**版本对比：**

| | 当前（旧） | 目标（新） |
|---|---|---|
| App 版本 | 0.6.3 | **0.9.0** |
| 内嵌 `@deepseek-ai/dsh` | 0.1.1-rc.2 | **0.1.5-rc.2** |
| 签名 | `adhoc`（无 Team ID） | **Notarized Developer ID** |
| Team ID | 无 | `93RLD96LCP` |
| 签发方 | — | Beijing Shuju Xiangsu Intelligence Technology Co., Ltd. |

---

## 五、你需要注意的坑（重要）

### 坑 1：`update-skip.json` 把 0.9.0 标记为"已跳过"

```
文件: ~/Library/Application Support/dsh-desktop/update-skip.json
内容: { "version": "0.9.0" }
```

**这是你（用户）之前可能主动点了"跳过此版本"留下的**。应用内代码逻辑是：

```js
function shouldOfferUpdate(version, skippedVersion, manual) {
  return manual || version !== skippedVersion;
}
```

即：自动检查更新时，因为 `0.9.0 === skippedVersion`，**应用永远不会再提示升级到 0.9.0**。只有手动检查（`manual = true`）才会绕过。

**两种处理方式，选一个：**

- **方案 A（推荐）**：手动替换 app 后，**删除或清空这个文件**，否则以后每次检查更新都会被跳过逻辑影响：
  ```bash
  rm ~/Library/Application\ Support/dsh-desktop/update-skip.json
  ```
- **方案 B（更省事，但没验证过）**：根本不用手动替换，直接打开 DSH Desktop → 设置 → 检查更新 → **手动触发**（manual=true 会绕过 skip）。但前一个 agent **没有验证**应用内更新的 UI 入口和可用性，所以这条路径有不确定性。

### 坑 2：`/Applications` 需要 sudo，且前一个 agent 被沙箱挡住了

- `/Applications` 对当前用户 **不可写**（`drwxr-xr-x root:admin`），必须 `sudo`
- 前一个 agent 的文件沙箱只允许写 `~/Downloads`，且 `sudo` 被拦截（`/usr/bin/sudo: Operation not permitted`）
- **所以安装步骤必须由你（或一个有完整权限的 agent）执行**

### 坑 3：`~/.npm` 是坏的（与本任务无关，但别顺手用 npm 升级）

`npm` 所有命令都报 `EPERM`，因为缓存里有 root 属主文件。**不要试图用 npm 升级 DSH**。如果以后要修：

```bash
sudo chown -R 501:20 "~/.npm"
```

### 坑 4：确认 DSH Desktop 已完全退出

前一个 agent 无法执行 `ps`（沙箱拦截），**没能确认应用是否在运行**。替换前请自行确认：

```bash
pgrep -fl "DSH Desktop"     # 应该没有输出
```

有输出就先退出应用，否则可能出现文件占用或升级后行为异常。

---

## 六、执行步骤

### 步骤 1：确认应用已退出

```bash
pgrep -fl "DSH Desktop" || echo "已退出，可以继续"
```

### 步骤 2：备份当前版本

注意：`/Applications/DSH Desktop.app.bak` **已经存在一个旧备份（也是 494M）**，别覆盖错。建议用带版本号的名字：

```bash
sudo mv "/Applications/DSH Desktop.app" "/Applications/DSH Desktop.app.0.6.3-backup"
```

### 步骤 3：安装 0.9.0

```bash
sudo ditto "~/Downloads/DSH-0.9.0-staged/DSH Desktop.app" "/Applications/DSH Desktop.app"
```

> 用 `ditto` 而不是 `cp -R`：`ditto` 会正确保留签名、扩展属性和资源分支。

### 步骤 4：清除 quarantine 属性（如果被自动打上）

```bash
sudo xattr -dr com.apple.quarantine "/Applications/DSH Desktop.app" 2>/dev/null || true
```

### 步骤 5：清除 skip 标记（见坑 1）

```bash
rm -f ~/Library/Application\ Support/dsh-desktop/update-skip.json
```

### 步骤 6：验证安装

```bash
# 版本应为 0.9.0
/usr/libexec/PlistBuddy -c "Print :CFBundleShortVersionString" "/Applications/DSH Desktop.app/Contents/Info.plist"

# 架构应为 x86_64
file "/Applications/DSH Desktop.app/Contents/MacOS/DSH Desktop"

# 签名应为 Notarized Developer ID
codesign -dv "/Applications/DSH Desktop.app" 2>&1 | head -6
spctl -a -vv "/Applications/DSH Desktop.app"
```

### 步骤 7：启动并确认用户数据完好

**关键：用户数据都在用户目录，替换 app 不会动它们。** 请确认以下路径仍然存在且内容合理：

```bash
# 凭据与配置（最重要，别丢）
cat ~/.dsh/settings.yaml
ls -la ~/.dsh/.credentials.yaml        # 应仍存在

# 会话历史
ls ~/.dsh/sessions/
ls ~/Library/Application\ Support/dsh-desktop/harness/sessions/

# 应用状态
ls ~/Library/Application\ Support/dsh-desktop/
```

然后启动应用，确认：能正常打开、登录态还在、历史会话能加载、`~/.dsh/settings.yaml` 里的 `agent-default-model`（deepseek-v4-flash）等配置仍生效。

> ⚠️ 注意 `~/Library/Application Support/dsh-desktop/harness/` 下**也有一份** `settings.yaml`（819 字节，比 `~/.dsh/settings.yaml` 的 186 字节更"新"，最后修改 9-20 17:53）。升级后留意哪一份在生效。**升级前建议先备份整个 harness 目录**：
> ```bash
> cp -R ~/Library/Application\ Support/dsh-desktop/harness ~/Downloads/dsh-harness-backup-$(date +%Y%m%d)
> ```

### 步骤 8：确认无误后清理

确认新版运行正常 **几天后**，再删除备份释放空间（每个约 494–582M）：

```bash
sudo rm -rf "/Applications/DSH Desktop.app.0.6.3-backup"
sudo rm -rf "/Applications/DSH Desktop.app.bak"      # 更早的旧备份，同样 494M
rm -rf "~/Downloads/dsh-desktop-mac-x64.zip"
rm -rf "~/Downloads/DSH-0.9.0-staged"
```

前两个 `.bak` 加起来占了约 1G，清理前请确认新版稳定。

---

## 七、如果出问题：回滚

```bash
pgrep -fl "DSH Desktop"                        # 先退出应用
sudo rm -rf "/Applications/DSH Desktop.app"
sudo mv "/Applications/DSH Desktop.app.0.6.3-backup" "/Applications/DSH Desktop.app"
```

因为用户数据从未被触碰，回滚是干净且安全的。

---

## 八、风险与不确定性（请如实对待）

| 项 | 说明 |
|---|---|
| 应用内自动更新路径 | **未验证**。`update-skip.json` 的存在说明这条路径被跳过逻辑挡着，但不清楚 UI 上手动检查是否顺畅。**建议走手动替换**。 |
| 0.6.3 → 0.9.0 跨度 | 跨了 3 个 minor 版本（0.8.0/0.8.1/0.8.2），可能有配置格式迁移。`settings.yaml` 有 `.save` 备份文件（`settings.yaml.save`），说明历史上发生过配置重写，**升级后请检查配置是否被正确迁移**。 |
| `harness/settings.yaml` vs `~/.dsh/settings.yaml` | 两份配置并存，不确定升级后哪份优先。**升级前务必备份 harness 目录**。 |
| 0.9.1-beta 已发布 | 2026-09-18 发布，是 prerelease。**除非用户明确要求，否则不要装 beta**，装 v0.9.0 正式版。 |
| 完整授权 | 需要能执行 `sudo` 的完整权限环境；前一个 agent 的沙箱不允许。 |

---

## 九、给接手 agent 的最终清单

- [ ] 确认 `DSH Desktop` 进程已退出
- [ ] 备份 `harness` 目录到用户目录
- [ ] `sudo mv` 旧 app 为 `.0.6.3-backup`（**不要**覆盖已有的 `.bak`）
- [ ] `sudo ditto` 安装 `DSH-0.9.0-staged/DSH Desktop.app`
- [ ] 清除 quarantine 属性
- [ ] （如走手动替换）`rm` 掉 `update-skip.json`
- [ ] 验证版本 = 0.9.0、架构 = x86_64、签名 = Notarized
- [ ] 启动应用，验证登录态 / 会话历史 / 配置齐全
- [ ] 向用户报告结果；**不要**擅自删除备份，等用户确认稳定后再清理
