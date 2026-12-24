/**
 * TTS Manager —— 多 Provider 管理与自动 Fallback。
 *
 * 架构：
 *   - 持有多个 TTSProvider 实例（按优先级排序）
 *   - synthesize() 按优先级尝试，失败自动 fallback
 *   - 支持 EdgeTTS、Azure TTS、Local TTS、Mock TTS
 *
 * 使用：
 *   const manager = new TTSManager()
 *   manager.register(edgeTTSProvider, { priority: 1 })
 *   manager.register(azureTTSProvider, { priority: 2 })
 *   manager.register(mockTTSProvider, { priority: 100 })
 *   const audio = await manager.synthesize('你好')
 */

/** Provider 配置 */
// @typedef {Object} TTSProviderConfig
// @property {number} priority - 优先级（数字越小优先级越高）
// @property {boolean} [enabled] - 是否启用
// @property {Object} [options] - Provider 特定配置

/** Fallback 策略 */
// @typedef {Object} FallbackStrategy
// @property {number} [maxRetries] - 最大重试次数（默认 1）
// @property {number} [retryDelayMs] - 重试延迟（毫秒，默认 1000）
// @property {boolean} [enabled] - 是否启用 fallback（默认 true）

/** TTS Manager 配置 */
// @typedef {Object} TTSManagerConfig
// @property {FallbackStrategy} [fallback] - Fallback 策略
// @property {string} [defaultProviderId] - 默认 Provider ID

export class TTSManager {
  /** @type {Map<string, { provider: any, config: any }>} */
  providers = new Map()
  /** @type {FallbackStrategy} */
  fallbackStrategy
  /** @type {string | undefined} */
  defaultProviderId

  constructor(config = {}) {
    this.fallbackStrategy = {
      maxRetries: config.fallback?.maxRetries ?? 1,
      retryDelayMs: config.fallback?.retryDelayMs ?? 1000,
      enabled: config.fallback?.enabled ?? true,
    }
    this.defaultProviderId = config.defaultProviderId
  }

  /**
   * 注册 TTS Provider
   * @param {Object} provider TTSProvider 实例
   * @param {Object} config Provider 配置（优先级等）
   */
  register(provider, config) {
    this.providers.set(provider.id, { provider, config })
  }

  /**
   * 移除 TTS Provider
   * @param {string} id Provider ID
   */
  unregister(id) {
    return this.providers.delete(id)
  }

  /**
   * 获取所有已注册的 Provider（按优先级排序）
   */
  getProviders() {
    return Array.from(this.providers.values())
      .sort((a, b) => a.config.priority - b.config.priority)
  }

  /**
   * 获取启用的 Provider（按优先级排序）
   */
  getEnabledProviders() {
    return this.getProviders().filter(p => p.config.enabled !== false)
  }

  /**
   * 获取指定 ID 的 Provider
   */
  getProvider(id) {
    return this.providers.get(id)?.provider
  }

  /**
   * 设置默认 Provider
   */
  setDefaultProvider(id) {
    if (!this.providers.has(id)) return false
    this.defaultProviderId = id
    return true
  }

  /**
   * 获取当前默认 Provider
   */
  getDefaultProvider() {
    if (this.defaultProviderId) {
      return this.getProvider(this.defaultProviderId)
    }
    // 返回优先级最高的启用 Provider
    const enabled = this.getEnabledProviders()
    return enabled.length > 0 ? enabled[0].provider : undefined
  }

  /**
   * 合成语音（带 fallback）
   * @param {string} text 待合成文本
   * @param {Object} options 合成选项
   * @returns {Promise<Object>} AudioOutput
   */
  async synthesize(text, options) {
    const enabledProviders = this.getEnabledProviders()
    if (enabledProviders.length === 0) {
      throw new Error('[TTSManager] no enabled TTS providers')
    }

    let lastError

    for (const { provider } of enabledProviders) {
      try {
        const audio = await provider.synthesize(text, options)
        return audio
      } catch (error) {
        lastError = error instanceof Error ? error : new Error(String(error))
        console.warn(`[TTSManager] provider ${provider.id} failed:`, lastError.message)

        if (!this.fallbackStrategy.enabled) {
          throw lastError
        }

        // 等待重试延迟
        if (this.fallbackStrategy.retryDelayMs) {
          await new Promise(resolve => setTimeout(resolve, this.fallbackStrategy.retryDelayMs))
        }
      }
    }

    throw lastError ?? new Error('[TTSManager] all TTS providers failed')
  }

  /**
   * 流式合成（带 fallback）
   * @param {string} text 待合成文本
   * @param {Object} options 合成选项
   */
  async *synthesizeStream(text, options) {
    const enabledProviders = this.getEnabledProviders()
    if (enabledProviders.length === 0) {
      throw new Error('[TTSManager] no enabled TTS providers')
    }

    for (const { provider } of enabledProviders) {
      if (!provider.synthesizeStream) continue

      try {
        yield* provider.synthesizeStream(text, options)
        return
      } catch (error) {
        console.warn(`[TTSManager] stream provider ${provider.id} failed:`, error)
        if (!this.fallbackStrategy.enabled) {
          throw error
        }
      }
    }

    throw new Error('[TTSManager] no streaming TTS providers available')
  }

  /**
   * 检查 Provider 健康状态
   */
  async healthCheck() {
    const results = new Map()

    for (const [id, { provider }] of this.providers) {
      try {
        // 尝试合成空文本（应该失败，但不抛出网络错误）
        await provider.synthesize('测试')
        results.set(id, true)
      } catch {
        results.set(id, false)
      }
    }

    return results
  }
}

/**
 * 创建默认 TTS Manager（带常见 Provider）
 */
export function createDefaultTTSManager() {
  const manager = new TTSManager({
    fallback: {
      enabled: true,
      maxRetries: 1,
      retryDelayMs: 1000,
    },
  })

  return manager
}
