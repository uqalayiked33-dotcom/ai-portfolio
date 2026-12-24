# DSH Hello World Plugin

这是一个 DeepSeek Harness (DSH) 的 Hello World 插件示例，演示了如何创建一个基本的 Cordis 插件。

## 功能

- 在插件加载时输出 "Hello World from DSH plugin!" 日志
- 监听 `session/create` 事件，当新会话创建时输出日志
- 监听 `agent/start` 事件，当 Agent 启动时输出日志

## 安装

1. 将插件文件复制到 DSH web profile 的 node_modules 目录：
   ```bash
   cp -r dsh-hello-plugin ~/.dsh/profiles/web/node_modules/
   ```

2. 编辑 `~/.dsh/profiles/web/cordis.patch.yml`，添加以下内容：
   ```yaml
   - insert:
       - id: hello-plugin
         name: 'dsh-hello-plugin'
   ```

3. 重启 DSH Desktop 应用

## 文件结构

```
dsh-hello-plugin/
├── package.json    # 包含 DSH bundle 声明
├── cordis.yml      # Cordis 配置文件
└── hello.js        # 插件代码
```

## 开发

插件代码使用 ES Module 格式，导出以下内容：

- `name`: 插件名称（可选）
- `apply(ctx)`: 插件入口函数，接收 Cordis Context 对象

## 测试

运行验证脚本：
```bash
node verify-plugin.js
```

## 日志输出

插件加载后，DSH 会输出类似以下日志：
```
[INFO] Hello World from DSH plugin!
[INFO] [hello-plugin] New session created!
[INFO] [hello-plugin] Agent started, ready to assist!
```

## 注意事项

- 这是一个开发示例，用于学习 DSH 插件开发
- 生产环境中请根据需要修改插件逻辑
- 确保 DSH Desktop 应用已正确安装并配置
