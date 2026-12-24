# 2048 私人单机版

一款完全本地运行、不访问网络的 2048 手机游戏，采用 Gabriele Cirulli 2014 年原作的经典 Beige 配色。

## 交付物

| 文件 | 说明 |
|---|---|
| `deliver/2048-v1.1.apk` | 已签名安装包（2.4 MB），修正了加分飘字导致画面抖动的问题 |
| `deliver/2048-v1.1.zip` | 上述 APK 的 zip 封装，供微信传输（绕过微信改后缀/拦截） |
| `app/src/main/assets/` | 游戏全部源码（HTML/CSS/JS，未混淆） |
| `app/src/main/java/` | Android WebView 壳源码 |

## 安装方法

**方式一：数据线**
1. 手机开启「开发者选项」→「USB 调试」，连接电脑
2. 执行 `adb install deliver/2048-v1.0.apk`

**方式二：直接传输**
把 `deliver/2048-v1.1.apk` 通过邮件 / 网盘 / QQ 发到手机，
在手机文件管理器中点击安装（需允许「安装未知应用」权限）。

> **微信传输请用 zip**：微信会修改 `.apk` 后缀（变成 `.apk.1`），
> 部分场景下还会把安装包识别为非安全文件导致无法安装。
> 改用 `deliver/2048-v1.1.zip`，手机上下载后解压，得到 `.apk` 再安装。
> 注意：**只解压外层 zip，不要解压 APK 本身** —— APK 本身就是安装包，
> 解压后会得到一堆散文件（AndroidManifest.xml、classes.dex 等）而无法安装。

## 玩法

| 操作 | 说明 |
|---|---|
| 滑动屏幕 | 上下左右移动全部方块 |
| 方向键 / WASD / HJKL | 键盘操作（外接键盘时） |
| 「新游戏」按钮 | 重开一局 |
| 「撤销」按钮 | 回退一格（仅上一步有效，用后失效） |
| 合成 2048 后 | 显示胜利提示，可选「继续挑战」冲击更高分 |

## 功能特性

- **经典 Beige 主题**：米白底 `#faf8ef`、棋盘 `#bbada0`、2/4 为 `#eee4da`/`#ede0c8`、
  8→64 橙红渐变、128→2048 金黄并带金色外发光、2048 以上为近黑 `#3c3a32`
- **方块动画**：移动平滑过渡、新块缩放出现、合并弹跳、得分 `+N` 飘字上浮
- **音效**：WebAudio 实时合成（移动/合并/胜利/失败），无需音频文件，不发声时静默降级
- **最高分记录**：本地持久化保存
- **断点续玩**：退出应用后重进，棋盘、分数、游戏状态完整恢复
- **撤销**：可回退一步误操作
- **死局判定**：棋盘满且无可合并时正确显示结束（含从外部恢复局面时重新判定）
- **全屏沉浸**：隐藏状态栏与导航栏，锁定竖屏，无广告、无内购、无权限申请

## 技术说明

- **架构**：原生 Android WebView 壳 + 内置 HTML5 游戏，游戏逻辑与界面全部本地运行
- **不申请任何权限**：无网络、无存储、无位置权限，完全单机
- **minSdk 24**（Android 7.0+），**targetSdk 36**
- 拦截一切外链跳转，`shouldOverrideUrlLoading` 返回 true
- 数据仅存于 `localStorage`，卸载即清除

## 重新构建

需要 JDK 17+、Android SDK（android-36、build-tools 35.0.0）：

```bash
cd 2048-app
export JAVA_HOME=/path/to/jdk17
export ANDROID_HOME=~/Library/Android/sdk

# Debug 包
gradle assembleDebug

# Release 签名包（使用 signing.properties 中的本地 keystore）
gradle assembleRelease
```

产物位于 `app/build/outputs/apk/`。

**签名信息**：keystore 为 `private2048.jks`，别名 `private2048`，
证书 `CN=Private 2048, OU=Personal, O=Private, C=CN`，有效期 10000 天。
此签名仅用于私人自用分发，与任何官方渠道无关。

## 测试

游戏引擎与 DOM 集成共 47 项测试全部通过（引擎 22 项 + 界面 25 项），覆盖：

- 四方向移动、合并规则（含 `[2,2,2,2]` → `[4,4]` 单次合并、不连锁合并）
- 无效移动检测、新增方块、胜利/失败判定
- 序列化与恢复、撤销流程、localStorage 持久化
- 键盘与点击驱动、遮罩显示、「继续挑战」交互
- Beige 主题色值校验
