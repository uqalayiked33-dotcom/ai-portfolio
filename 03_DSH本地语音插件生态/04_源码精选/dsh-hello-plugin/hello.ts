import type { Context } from '@deepseek-ai/cordis'

export const name = 'hello-plugin'

export function apply(ctx: Context) {
  ctx.logger.info('Hello World from DSH plugin!')

  // 监听会话创建事件
  ctx.on('session/create', () => {
    ctx.logger.info('[hello-plugin] New session created!')
  })

  // 监听 agent 启动事件
  ctx.on('agent/start', () => {
    ctx.logger.info('[hello-plugin] Agent started, ready to assist!')
  })
}
