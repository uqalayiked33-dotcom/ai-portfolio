/**
 * dsh-voice-runtime 浏览器端 bundle。
 *
 * 由 dsh-client-modules 通过 package.json 的 `dsh.client` 声明加载
 * （`/plugins/dsh-voice-runtime/client.js`），在 DSH Desktop 的聊天界面
 * 输入框右侧（conversation.input.right slot）注入一个语音输入按钮。
 *
 * 录音走**浏览器侧** navigator.mediaDevices.getUserMedia + MediaRecorder：
 *   DSH Desktop 主进程已放行 media 权限，Chromium 会自动触发 macOS TCC
 *   弹窗并把音频归因到 io.dsh.desktop。录好的 webm/opus 编码通过
 *   voiceRpc.recognize({wavBase64, mimeType}) 发到宿主，由 FasterWhisper
 *   转写为文本。
 *
 * 交互：
 *   1. 点击按钮 → getUserMedia + MediaRecorder.start() → 按钮变红（录音中）。
 *   2. 再次点击 → MediaRecorder.stop() → 取 blob → base64 → voiceRpc.recognize。
 *   3. 识别文本通过 inputActions.setDraft 填入输入框。
 *
 * 状态：idle（麦克风）/ listening（录音中，红点脉冲）/ processing（识别中，禁用）/ error。
 *
 * 样式全部使用 --dsw-* / --dsh-* 主题变量，跟随 DSH 全局亮/暗主题。
 */

window.__ModuleLoader__.load({
  id: 'dsh-voice-runtime',
  factory: (require) => {
    var module = { exports: {} }
    var exports = module.exports
    Object.defineProperty(exports, Symbol.toStringTag, { value: 'Module' })

    const React = require('react')
    const { z } = require('zod')

    // ── 样式 ──────────────────────────────────────────────────────────
    const css = [
      '/* dsh-voice-runtime: 语音输入按钮 */',
      '.vrt-btn{display:inline-flex;align-items:center;justify-content:center;width:28px;height:28px;flex:none;padding:0;margin:0 2px;border:none;border-radius:8px;background:transparent;color:var(--dsw-alias-label-secondary,#8a8f98);cursor:pointer;transition:color .15s ease,background-color .15s ease}',
      '.vrt-btn:hover{background:var(--dsw-alias-interactive-bg-hover,rgba(128,128,128,.12));color:var(--dsw-alias-label-primary,#1f2329)}',
      '.vrt-btn:disabled{opacity:.45;cursor:default}',
      '.vrt-btn[data-recording="true"]{color:#ef4444;background:rgba(239,68,68,.12);animation:vrt-pulse 1.2s ease-in-out infinite}',
      '.vrt-btn[data-processing="true"]{color:#f59e0b;cursor:wait}',
      '.vrt-btn[data-error="true"]{color:#ef4444;background:rgba(239,68,68,.12)}',
      '@keyframes vrt-pulse{0%,100%{opacity:1}50%{opacity:.55}}',
      '.vrt-btn svg{width:16px;height:16px;display:block}',
    ].join('\n')
    if (typeof document !== 'undefined' && document.querySelector('style[data-plugin-css="dsh-voice-runtime/voice-button.css"]') === null) {
      const tag = document.createElement('style')
      tag.dataset.plugin = 'dsh-voice-runtime'
      tag.dataset.pluginCss = 'dsh-voice-runtime/voice-button.css'
      tag.textContent = css
      document.head.appendChild(tag)
    }

    // ── 图标 ──────────────────────────────────────────────────────────
    const MicrophoneIcon = () =>
      React.createElement(
        'svg',
        { viewBox: '0 0 24 24', fill: 'none', stroke: 'currentColor', strokeWidth: 2, strokeLinecap: 'round', strokeLinejoin: 'round' },
        React.createElement('path', { d: 'M12 2a3 3 0 0 0-3 3v7a3 3 0 0 0 6 0V5a3 3 0 0 0-3-3Z' }),
        React.createElement('path', { d: 'M19 10v2a7 7 0 0 1-14 0v-2' }),
        React.createElement('line', { x1: '12', y1: '19', x2: '12', y2: '22' }),
        React.createElement('line', { x1: '8', y1: '22', x2: '16', y2: '22' }),
      )

    const StopIcon = () =>
      React.createElement(
        'svg',
        { viewBox: '0 0 24 24', fill: 'currentColor', stroke: 'currentColor', strokeWidth: 2, strokeLinecap: 'round', strokeLinejoin: 'round' },
        React.createElement('rect', { x: '6', y: '6', width: '12', height: '12', rx: '2' }),
      )

    // ── Typert 清单（仅 recognize 仍被使用；recordStart/Stop/Cancel 保留描述符以兼容旧 host 端点）──
    const fail = (what, type) => { throw new Error(`voiceRpc: ${what} must be ${type}`) }
    function codecOf(parse) { return { parse } }
    const inputCodec = codecOf((v) => {
      if (v === null || typeof v !== 'object') fail('input', 'object')
      return v
    })
    // 必须用真正的 zod schema 声明 result 字段，否则 mode: 'strict' 框架会把
    // 未声明的字段（含 text）全部 strip 掉。.passthrough() 保留任何额外字段。
    const recognizeResultSchema = z.object({
      text: z.string(),
      confidence: z.number().optional(),
      provider: z.string(),
    }).passthrough()
    const recognizeResultCodec = recognizeResultSchema

    // ── Typert Remote 贡献（挂载 voiceRpc 命名空间到 ctx.remote）───────
    const CONTRIBUTION = {
      package: 'dsh-voice-runtime',
      descriptors: [
        {
          id: 'dsh-voice-runtime#voiceRpc/recognize',
          service: 'voiceRpc',
          namespace: 'voiceRpc',
          method: 'recognize',
          invocation: { kind: 'direct' },
          parameters: [
            { name: 'input', wire: 'input', source: 'json', codec: { mode: 'strict', typeSymbol: 'dsh-voice-runtime#RecognizeInput', schema: inputCodec } },
          ],
          result: { mode: 'passthrough', typeSymbol: 'dsh-voice-runtime#RecognizeResult', schema: recognizeResultCodec },
        },
      ],
    }

    // ── 浏览器录音状态（模块级单例）────────────────────────────────────
    let mediaStream = null
    let mediaRecorder = null
    let recordedChunks = []
    let recorderMimeType = ''
    let recordingStartAt = 0

    /** 选出浏览器实际支持的 MediaRecorder mimeType。Chromium 偏好 webm/opus。 */
    function pickRecorderMimeType() {
      if (typeof MediaRecorder === 'undefined') return ''
      const candidates = [
        'audio/webm;codecs=opus',
        'audio/webm',
        'audio/ogg;codecs=opus',
        'audio/ogg',
      ]
      for (const c of candidates) {
        try { if (MediaRecorder.isTypeSupported(c)) return c } catch {}
      }
      return ''
    }

    /** Blob → base64（不含 data: 前缀）。 */
    function blobToBase64(blob) {
      return new Promise((resolve, reject) => {
        const reader = new FileReader()
        reader.onloadend = () => {
          const s = String(reader.result || '')
          const i = s.indexOf(',')
          resolve(i >= 0 ? s.slice(i + 1) : s)
        }
        reader.onerror = () => reject(reader.error || new Error('FileReader failed'))
        reader.readAsDataURL(blob)
      })
    }

    /** 释放麦克风与 MediaRecorder 资源（不抛错）。 */
    function releaseRecorder() {
      try { mediaStream?.getTracks().forEach((t) => { try { t.stop() } catch {} }) } catch {}
      mediaStream = null
      mediaRecorder = null
      recordedChunks = []
      recordingStartAt = 0
    }

    /** 在 voiceRpc 命名空间上调用 recognize，返回 ASR 结果。 */
    async function callRecognize(voiceRpcRef, base64, mimeType, language) {
      if (!voiceRpcRef?.recognize) {
        return { text: '', provider: 'none', error: 'voiceRpc.recognize not mounted' }
      }
      const payload = { wavBase64: base64, mimeType }
      if (language) payload.language = language
      try {
        const res = await voiceRpcRef.recognize(payload)
        return res || { text: '', provider: 'none', error: 'empty response' }
      } catch (err) {
        console.error('[VoiceButton] recognize failed:', err)
        return { text: '', provider: 'none', error: err?.message || String(err) }
      }
    }

    // ── VoiceButton 组件 ─────────────────────────────────────────────
    function VoiceButton(props) {
      const sessionId = props.sessionId
      const onRecordStart = props.onRecordStart
      const onRecordStop = props.onRecordStop
      const inputActions = props.inputActions
      const [phase, setPhase] = React.useState('idle') // idle | listening | processing | error
      const [errorMsg, setErrorMsg] = React.useState('')
      const [lastText, setLastText] = React.useState('') // 调试：上次识别到的文字

      // 会话切换时复位并释放可能残留的录音
      React.useEffect(() => {
        setPhase('idle')
        setErrorMsg('')
        return () => { releaseRecorder() }
      }, [sessionId])

      if (!sessionId) return null

      const toggle = async (e) => {
        e?.stopPropagation?.()
        e?.preventDefault?.()
        if (phase === 'processing') return

        if (phase === 'idle' || phase === 'error') {
          // 开始录音（浏览器侧 getUserMedia + MediaRecorder）
          setPhase('processing')
          setErrorMsg('')
          try {
            const res = await onRecordStart()
            if (res?.started) {
              setPhase('listening')
            } else {
              setErrorMsg(res?.error || `failed to start recording: ${JSON.stringify(res)}`)
              setPhase('error')
              window.setTimeout(() => setPhase((p) => (p === 'error' ? 'idle' : p)), 4000)
            }
          } catch (err) {
            console.error('[VoiceButton] recordStart failed:', err)
            setErrorMsg(err?.message || String(err))
            setPhase('error')
            window.setTimeout(() => setPhase((p) => (p === 'error' ? 'idle' : p)), 4000)
          }
        } else if (phase === 'listening') {
          // 停止录音 → 转写
          setPhase('processing')
          try {
            const res = await onRecordStop()
            const text = res?.text || ''
            // 调试：把收到的 text 前 30 字显示在按钮 title 上，鼠标悬停即可看到。
            // 同时打印完整结构到 console。这样能立刻判断是 RPC 没传 text，还是 setDraft 没生效。
            console.log('[VoiceButton] recognize result:', res)
            if (text) {
              window.__voiceLastText = text
              window.__voiceLastRes = res
              setLastText(text)
            }
            if (text && inputActions?.setDraft) {
              inputActions.setDraft(text)
              setPhase('idle')
            } else if (res?.error) {
              setErrorMsg(res.error)
              setPhase('error')
              window.setTimeout(() => setPhase((p) => (p === 'error' ? 'idle' : p)), 4000)
            } else {
              setErrorMsg('未识别到语音（可能太短或没说话）')
              setPhase('error')
              window.setTimeout(() => setPhase((p) => (p === 'error' ? 'idle' : p)), 3000)
            }
          } catch (err) {
            console.error('[VoiceButton] recordStop failed:', err)
            setErrorMsg(err?.message || String(err))
            setPhase('error')
            window.setTimeout(() => setPhase((p) => (p === 'error' ? 'idle' : p)), 4000)
          }
        }
      }

      const recording = phase === 'listening'
      const processing = phase === 'processing'
      const error = phase === 'error'
      const label = error
        ? errorMsg || '语音不可用'
        : recording
          ? '停止录音'
          : processing
            ? '处理中…'
            : lastText
              ? `已识别：${lastText.slice(0, 20)}${lastText.length > 20 ? '…' : ''}`
              : '语音输入'
      return React.createElement(
        'button',
        {
          type: 'button',
          className: 'vrt-btn',
          'data-recording': recording ? 'true' : 'false',
          'data-processing': processing ? 'true' : 'false',
          'data-error': error ? 'true' : 'false',
          title: label,
          'aria-label': label,
          disabled: processing,
          onClick: toggle,
        },
        recording
          ? React.createElement(StopIcon)
          : React.createElement(MicrophoneIcon),
      )
    }

    // ── Client 插件入口 ──────────────────────────────────────────────
    async function apply(ctx) {
      const slots = ctx.get('slots')
      if (slots === undefined) return

      // 挂载 voiceRpc 命名空间到 ctx.remote
      let mounted = false
      try {
        const remote = ctx.get('remote')
        if (remote && typeof remote.$mount === 'function') {
          await remote.$mount(CONTRIBUTION)
          mounted = true
        }
      } catch (err) {
        console.error('[VoiceButton] $mount voiceRpc failed:', err?.message)
      }

      const getVoiceRpc = () => {
        if (!mounted) return null
        try {
          return ctx.get('remote.voiceRpc') ?? null
        } catch {
          return null
        }
      }

      /** 浏览器侧开始录音：getUserMedia + MediaRecorder.start()。 */
      const onRecordStart = async () => {
        if (mediaRecorder) return { started: false, error: 'already recording' }
        const rpc = getVoiceRpc()
        if (!rpc?.recognize) {
          return { started: false, error: 'voiceRpc.recognize not mounted（请确认插件 host 已加载）' }
        }
        if (typeof navigator === 'undefined' || !navigator.mediaDevices?.getUserMedia) {
          return { started: false, error: '当前环境不支持 getUserMedia' }
        }
        if (typeof MediaRecorder === 'undefined') {
          return { started: false, error: '当前环境不支持 MediaRecorder' }
        }
        try {
          mediaStream = await navigator.mediaDevices.getUserMedia({
            audio: { echoCancellation: true, noiseSuppression: true, channelCount: 1 },
            video: false,
          })
        } catch (err) {
          const name = err?.name || ''
          const msg = err?.message || String(err)
          if (name === 'NotAllowedError' || name === 'PermissionDeniedError') {
            return { started: false, error: '麦克风权限被拒，请在系统设置→隐私与安全性→麦克风里允许 DSH Desktop' }
          }
          if (name === 'NotFoundError') return { started: false, error: '没找到可用的麦克风设备' }
          return { started: false, error: `getUserMedia 失败：${msg}` }
        }
        recorderMimeType = pickRecorderMimeType()
        try {
          mediaRecorder = recorderMimeType
            ? new MediaRecorder(mediaStream, { mimeType: recorderMimeType })
            : new MediaRecorder(mediaStream)
        } catch (err) {
          releaseRecorder()
          return { started: false, error: `MediaRecorder 初始化失败：${err?.message || err}` }
        }
        recordedChunks = []
        mediaRecorder.ondataavailable = (ev) => {
          if (ev.data && ev.data.size > 0) recordedChunks.push(ev.data)
        }
        mediaRecorder.onerror = (ev) => {
          console.error('[VoiceButton] MediaRecorder error:', ev?.error || ev)
        }
        // 每 250ms 产出一个 chunk，便于停止时立即拿到所有数据
        mediaRecorder.start(250)
        recordingStartAt = Date.now()
        return { started: true, mimeType: recorderMimeType || 'audio/webm' }
      }

      /** 浏览器侧停止录音：MediaRecorder.stop() → blob → base64 → voiceRpc.recognize()。 */
      const onRecordStop = async () => {
        if (!mediaRecorder) return { text: '', provider: 'none', error: 'not recording' }
        const recorder = mediaRecorder
        const stream = mediaStream
        const chunks = recordedChunks
        const mime = recorderMimeType || (recorder.mimeType) || 'audio/webm'
        // 等待 stop 事件
        await new Promise((resolve) => {
          if (recorder.state === 'inactive') return resolve()
          const onStop = () => resolve()
          recorder.addEventListener('stop', onStop, { once: true })
          // 兜底超时
          setTimeout(resolve, 2000)
          try { recorder.stop() } catch { resolve() }
        })
        // 释放麦克风
        try { stream?.getTracks().forEach((t) => { try { t.stop() } catch {} }) } catch {}
        mediaRecorder = null
        mediaStream = null
        recordedChunks = []
        recordingStartAt = 0

        const blob = new Blob(chunks, { type: mime })
        if (blob.size < 256) {
          return { text: '', provider: 'none', error: `录音过短（${blob.size} bytes），可能没说话` }
        }
        // 额外用真实录音时长兜底（blob 大小不能反映 opus 的真实时长），
        // < 1 秒基本不可能被 ASR 识别，提前给明确提示，节省 ASR 调用。
        if (recordingStartAt && Date.now() - recordingStartAt < 1000) {
          return { text: '', provider: 'none', error: '录音不到 1 秒，请按住说话久一点' }
        }
        let base64
        try {
          base64 = await blobToBase64(blob)
        } catch (err) {
          return { text: '', provider: 'none', error: `音频读取失败：${err?.message || err}` }
        }
        // 取用户设置的语言（localStorage 优先），不强制
        let language
        try {
          const stored = window.localStorage?.getItem?.('dsh.voice.language')
          if (stored) language = stored
        } catch {}
        const rpc = getVoiceRpc()
        return await callRecognize(rpc, base64, mime, language)
      }

      slots.inject('conversation.input.right', () => {
        const dispose = slots.register({
          name: 'conversation.input.right',
          id: 'voice-button',
          order: 100,
          locale: 'voice-runtime',
          inject: () => ({ onRecordStart, onRecordStop }),
        }, VoiceButton)
        return dispose
      })
    }

    const inject = [
      'slots',
      'remote',
    ]

    exports.apply = apply
    exports.inject = inject
    return module.exports
  },
})
