#!/usr/bin/env node
// ── TTS Manager Fallback 测试 ─────────────────────────────────────
// 测试 TTS Manager 的多 Provider 和 fallback 机制。
// ──────────────────────────────────────────────────────────────────

import { TTSManager } from '~/Desktop/oppencode/dsh-voice-runtime/providers/tts/manager.js'
import { MockTTSProvider } from '~/Desktop/oppencode/dsh-voice-runtime/providers/tts/mock.js'

console.log('=== TTS Manager Fallback 测试 ===\n')

// ── 1. 创建失败的 Provider（模拟 EdgeTTS 网络问题）──────────────
class FailingTTSProvider {
  constructor(id, failMessage) {
    this.id = id
    this.displayName = `Failing TTS (${id})`
    this.failMessage = failMessage
  }

  async synthesize(text, options) {
    throw new Error(this.failMessage)
  }
}

// ── 2. 创建成功的 Provider ────────────────────────────────────────
class WorkingTTSProvider {
  constructor(id) {
    this.id = id
    this.displayName = `Working TTS (${id})`
  }

  async synthesize(text, options) {
    const payload = `WORKING-TTS:${text ?? ''}`
    const data = new TextEncoder().encode(payload).buffer
    return {
      mimeType: 'audio/wav',
      data,
      metadata: { provider: this.id },
    }
  }
}

// ── 3. 测试场景 ──────────────────────────────────────────────────
console.log('1. 测试场景 1: 所有 Provider 失败')
console.log('   预期: 抛出错误\n')

const manager1 = new TTSManager({
  fallback: { enabled: true, maxRetries: 1, retryDelayMs: 100 },
})
manager1.register(new FailingTTSProvider('failing-1', '网络错误'), { priority: 1 })
manager1.register(new FailingTTSProvider('failing-2', '连接超时'), { priority: 2 })

try {
  await manager1.synthesize('测试')
  console.log('   ❌ 应该抛出错误')
} catch (error) {
  console.log('   ✅ 正确抛出错误:', error.message)
}

console.log('\n2. 测试场景 2: 第一个 Provider 失败，第二个成功')
console.log('   预期: fallback 到第二个 Provider\n')

const manager2 = new TTSManager({
  fallback: { enabled: true, maxRetries: 1, retryDelayMs: 100 },
})
manager2.register(new FailingTTSProvider('failing', '网络错误'), { priority: 1 })
manager2.register(new WorkingTTSProvider('working'), { priority: 2 })

try {
  const audio = await manager2.synthesize('测试')
  console.log('   ✅ Fallback 成功')
  console.log('   - Provider:', audio.metadata?.provider)
  console.log('   - MIME 类型:', audio.mimeType)
} catch (error) {
  console.log('   ❌ Fallback 失败:', error.message)
}

console.log('\n3. 测试场景 3: 第一个 Provider 成功（不触发 fallback）')
console.log('   预期: 使用第一个 Provider\n')

const manager3 = new TTSManager({
  fallback: { enabled: true, maxRetries: 1, retryDelayMs: 100 },
})
manager3.register(new WorkingTTSProvider('working-1'), { priority: 1 })
manager3.register(new WorkingTTSProvider('working-2'), { priority: 2 })

try {
  const audio = await manager3.synthesize('测试')
  console.log('   ✅ 使用第一个 Provider')
  console.log('   - Provider:', audio.metadata?.provider)
} catch (error) {
  console.log('   ❌ 失败:', error.message)
}

console.log('\n4. 测试场景 4: Fallback 禁用')
console.log('   预期: 第一个 Provider 失败后直接抛出错误\n')

const manager4 = new TTSManager({
  fallback: { enabled: false },
})
manager4.register(new FailingTTSProvider('failing', '网络错误'), { priority: 1 })
manager4.register(new WorkingTTSProvider('working'), { priority: 2 })

try {
  await manager4.synthesize('测试')
  console.log('   ❌ 应该抛出错误')
} catch (error) {
  console.log('   ✅ 正确抛出错误:', error.message)
}

console.log('\n5. 测试场景 5: Provider 列表和优先级')
console.log('   预期: 按优先级排序\n')

const manager5 = new TTSManager()
manager5.register(new WorkingTTSProvider('low-priority'), { priority: 10 })
manager5.register(new WorkingTTSProvider('high-priority'), { priority: 1 })
manager5.register(new WorkingTTSProvider('medium-priority'), { priority: 5 })

const providers = manager5.getProviders()
console.log('   Provider 列表（按优先级排序）:')
providers.forEach(p => {
  console.log(`     - ${p.provider.id}: priority=${p.config.priority}`)
})

console.log('\n6. 测试场景 6: 设置默认 Provider')
console.log('   预期: 使用指定的默认 Provider\n')

const manager6 = new TTSManager()
manager6.register(new WorkingTTSProvider('provider-1'), { priority: 1 })
manager6.register(new WorkingTTSProvider('provider-2'), { priority: 2 })

manager6.setDefaultProvider('provider-2')
const defaultProvider = manager6.getDefaultProvider()
console.log('   默认 Provider:', defaultProvider?.id)

console.log('\n=== 测试完成 ===')
