# 乐训 Capacitor 安卓打包指南（本机构建已验证 · 2026-08-29）

本文件记录把乐训 Web PWA 打包为安卓 APK 的**已实测可行路径**。
重点：本机**未安装 Android Studio**，且 `dl.google.com`（Android SDK 官方分发域）在国内不可达，
因此改用「阿里云 Maven 镜像 + robolectric android-all 提供 android.jar」的国内源方案，
**全程无需 VPN**，2026-08-29 成功产出 `乐训-debug.apk`（4.3MB）。

## 一、已验证的环境清单

| 组件 | 版本/来源 | 安装位置 |
|------|-----------|----------|
| JDK | **Temurin 21.0.12.1**（清华 Adoptium 镜像） | `~/Library/Java/jdk-21.0.12.1+1` |
| Android 命令行工具 | `commandlinetools-mac-11076708_latest.zip` | `~/Library/Android/sdk/cmdline-tools/latest` |
| Android platform | **API 36**（Capacitor 7 要求 compileSdk 36） | `~/Library/Android/sdk/platforms/android-36/android.jar` |
| Gradle | 8.14.3（腾讯镜像） | wrapper 自动下载 |
| 构建依赖 | 阿里云 Maven（`google` + `public`） | gradle 缓存 |

> **注意 JDK 版本**：Capacitor 7 的 `capacitor-android` 模块要求 **Java 21**（报错「无效的源发行版：21」）。
> JDK 17 装了也没用，构建前必须把 `JAVA_HOME` 指向 JDK 21。

## 二、为什么不用 sdkmanager 装 SDK

`sdkmanager` 走 `dl.google.com` 下载 `platform` / `build-tools`，国内直连被墙、半开代理会
「Unexpected end of file from server」中断，实测无法装完。绕行方案：

1. **build-tools 不需要**：AGP 8.x 的 `aapt2` / `zipalign` / `apksigner` 均以 **Maven 构件**发布，
   从阿里云 `google` 仓库自动下载即可，无需本地 build-tools 目录（空的残留目录要删掉）。
2. **platform 只需要 `android.jar`**：用
   [`org.robolectric:android-all:16-robolectric-13921718`](https://maven.aliyun.com/repository/public/org/robolectric/android-all/)
   （含完整 Android framework classes，jar 即 zip）直接复制为 `platforms/android-36/android.jar`。
   构建时 AGP 只把它当 classpath 用，实测编译通过。

## 三、一次性安装步骤（已执行，供复现）

```bash
# 1) JDK 21（清华镜像）
curl -sL -o /tmp/jdk21.tar.gz \
  "https://mirrors.tuna.tsinghua.edu.cn/Adoptium/21/jdk/x64/mac/OpenJDK21U-jdk_x64_mac_hotspot_21.0.12.1_1.tar.gz"
mkdir -p ~/Library/Java && tar xzf /tmp/jdk21.tar.gz -C ~/Library/Java/

# 2) Android 命令行工具（dl.google.com，能连上时下载；失败可换时段重试）
curl -sL -o /tmp/clt.zip "https://dl.google.com/android/repository/commandlinetools-mac-11076708_latest.zip"
mkdir -p ~/Library/Android/sdk/cmdline-tools && unzip -q /tmp/clt.zip -d /tmp/clt-tmp
mv /tmp/clt-tmp/cmdline-tools ~/Library/Android/sdk/cmdline-tools/latest

# 3) platform android-36 的 android.jar（robolectric，阿里云 Maven Central 镜像）
mkdir -p ~/Library/Android/sdk/platforms/android-36
curl -sL -o /tmp/android-all.jar \
  "https://maven.aliyun.com/repository/public/org/robolectric/android-all/16-robolectric-13921718/android-all-16-robolectric-13921718.jar"
cp /tmp/android-all.jar ~/Library/Android/sdk/platforms/android-36/android.jar

# 4) Capacitor 依赖与安卓工程（npm 走 npmmirror）
npm install --registry=https://registry.npmmirror.com @capacitor/core @capacitor/cli @capacitor/android
npx cap add android
```

随后把 `android/build.gradle` 中两处 `google()` / `mavenCentral()` 换成阿里云镜像（本仓库已改），
并把 `gradle-wrapper.properties` 的 distributionUrl 换成腾讯镜像（本仓库已改）。

## 四、日常重新构建（改完 Web 代码后）

```bash
cd ~/Desktop/乐训
node scripts/sync-www.mjs            # 同步静态资源到 www/（Capacitor 的 webDir）
npx cap sync android                 # 拷贝 www → android/app/src/main/assets/public

export JAVA_HOME="$HOME/Library/Java/jdk-21.0.12.1+1/Contents/Home"
cd android && ./gradlew assembleDebug --no-daemon
cp app/build/outputs/apk/debug/app-debug.apk ../乐训-debug.apk
```

`android/local.properties` 已写入 `sdk.dir`；首次构建耗时约 4 分钟，后续约 1 分钟。

## 五、关键配置说明

- **`webDir` 必须是 `www` 而非 `.`**：Capacitor 拒绝 `"."`（会连 `node_modules` 一起打包）。
  根目录的静态资源由 `scripts/sync-www.mjs` 按 `sw.js` 的 `SHELL_ASSETS` 清单复制进 `www/`。
- **录音权限**：`android/app/src/main/AndroidManifest.xml` 已声明
  `<uses-permission android:name="android.permission.RECORD_AUDIO" />`。
- **aubio**：已内嵌于 `src/analysis/vendor/aubio.esm.js`（wasm base64 内嵌），随资产打包，离线可用。

## 六、待真机验证项

- **运行时授权**：Android 6+ 除 manifest 声明外还需运行时授予 `RECORD_AUDIO`。
  Capacitor 会自动处理 WebView 的 `PermissionRequest`，但若真机上录音**无声/无波形**，
  需在 `MainActivity` 启动时主动调用 `requestPermissions` 申请该权限（届时补一段 Java 代码即可）。
