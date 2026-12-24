/**
 * VoiceButton —— DSH Desktop 语音按钮组件。
 *
 * 注册到 conversation.session.header.actions slot。
 * 点击触发 voice/trigger 事件，启动语音交互。
 *
 * 使用 React.createElement（无 JSX 依赖）。
 */

// 语音状态
let isVoiceActive = false
let voiceState = 'IDLE'

/**
 * 注册 Voice UI
 * @param {import('@deepseek-ai/cordis').Context} ctx
 */
export function registerVoiceUI(ctx) {
  // 检查 slots 是否可用
  // slots 是 client-side 服务，host context 下不存在
  // cordis Proxy 会抛出 "cannot get property without inject"，需 try-catch
  let hasSlots = false
  try { hasSlots = !!ctx.slots } catch {}
  if (!hasSlots) {
    ctx.logger.warn('[Voice UI] ctx.slots not available, skipping UI registration')
    return
  }

  // 监听 voice/state 事件，更新按钮状态
  ctx.on('voice/state', (payload) => {
    voiceState = payload.state
    isVoiceActive = payload.state === 'LISTENING' || payload.state === 'PROCESSING'
    ctx.logger.info(`[Voice UI] State updated: ${voiceState}`)
  })

  // 注册语音按钮到 conversation.session.header.actions slot
  ctx.slots.inject('conversation.session.header.actions', () => {
    const dispose = ctx.slots.register({
      name: 'conversation.session.header.actions',
      id: 'voice-button',
      order: 100, // 在其他按钮之后
      locale: 'voice-runtime',
      inject: (sessionId) => ({
        // 注入给组件的属性
        sessionId,
        isRecording: isVoiceActive,
        onStartVoice: () => {
          ctx.logger.info('[Voice UI] Voice button clicked')
          ctx.emit('voice/trigger', {})
        },
      }),
    }, VoiceButton)

    ctx.logger.info('[Voice UI] Registered voice button in conversation.session.header.actions')
    return dispose
  })

  ctx.logger.info('[Voice UI] Voice UI registration complete')
}

// 麦克风图标 SVG（简化版）
const MicrophoneIcon = () => {
  return {
    type: 'svg',
    props: {
      viewBox: '0 0 24 24',
      width: 16,
      height: 16,
      fill: 'none',
      stroke: 'currentColor',
      strokeWidth: 2,
      strokeLinecap: 'round',
      strokeLinejoin: 'round',
    },
    children: [
      // 麦克风主体
      { type: 'path', props: { d: 'M12 1a3 3 0 0 0-3 3v8a3 3 0 0 0 6 0V4a3 3 0 0 0-3-3z' } },
      // 底座
      { type: 'path', props: { d: 'M19 10v2a7 7 0 0 1-14 0v-2' } },
      // 支架
      { type: 'line', props: { x1: 12, y1: 19, x2: 12, y2: 23 } },
      { type: 'line', props: { x1: 8, y1: 23, x2: 16, y2: 23 } },
    ],
  }
}

// 录音中动画图标
const RecordingIcon = () => {
  return {
    type: 'svg',
    props: {
      viewBox: '0 0 24 24',
      width: 16,
      height: 16,
      fill: 'none',
      stroke: 'red',
      strokeWidth: 2,
      strokeLinecap: 'round',
      strokeLinejoin: 'round',
    },
    children: [
      // 麦克风主体
      { type: 'path', props: { d: 'M12 1a3 3 0 0 0-3 3v8a3 3 0 0 0 6 0V4a3 3 0 0 0-3-3z' } },
      // 底座
      { type: 'path', props: { d: 'M19 10v2a7 7 0 0 1-14 0v-2' } },
      // 支架
      { type: 'line', props: { x1: 12, y1: 19, x2: 12, y2: 23 } },
      { type: 'line', props: { x1: 8, y1: 23, x2: 16, y2: 23 } },
      // 录音指示器（红色圆点）
      { type: 'circle', props: { cx: 12, cy: 12, r: 10, fill: 'red', opacity: 0.3 } },
    ],
  }
}

/**
 * VoiceButton 组件
 *
 * @param {Object} props - 组件属性
 * @param {Function} props.useSession - 获取当前会话
 * @param {string} props.sessionId - 当前会话 ID
 * @param {Function} props.useInput - 获取输入状态
 * @param {Object} props.inputActions - 输入操作
 * @param {Function} props.onStartVoice - 语音启动回调
 * @param {boolean} props.isRecording - 是否正在录音
 */
function VoiceButton(props) {
  const { sessionId, onStartVoice, isRecording } = props

  // 如果没有会话，不渲染按钮
  if (!sessionId) {
    return null
  }

  const handleClick = () => {
    if (isRecording) {
      // 如果正在录音，停止录音
      console.log('[VoiceButton] Stop recording')
    } else {
      // 启动语音交互
      console.log('[VoiceButton] Start voice interaction')
      if (onStartVoice) {
        onStartVoice()
      }
    }
  }

  return {
    type: 'button',
    props: {
      onClick: handleClick,
      title: isRecording ? '停止录音' : '语音输入 (Voice)',
      'aria-label': isRecording ? '停止录音' : '语音输入',
      disabled: false,
      style: {
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        width: '32px',
        height: '32px',
        padding: '4px',
        margin: '0 4px',
        border: '1px solid #ccc',
        borderRadius: '6px',
        backgroundColor: isRecording ? '#fee2e2' : '#f3f4f6',
        cursor: 'pointer',
        transition: 'all 0.2s ease',
      },
    },
    children: [isRecording ? RecordingIcon() : MicrophoneIcon()],
  }
}

// 导出默认组件
export default VoiceButton
