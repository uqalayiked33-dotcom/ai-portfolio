#!/usr/bin/env node
// dsh-voice-runtime 麦克风权限错误态 UI 模拟测试。
//
// 前置条件：DSH Desktop 已运行并开启 --remote-debugging-port=9222。
// 通过 CDP 在页面里 mock getUserMedia 抛 NotAllowedError，验证：
//   - host-denied   （permissions.query → denied）
//   - user-denied   （permissions.query → prompt）
//   - browser-denied（getUserMedia 缺失）
// 点击按钮后检查按钮进入错误态（data-error）与 title 提示，且 console 有分类日志。

const CDP_PORT = 9222
const CDP_URL = `http://127.0.0.1:${CDP_PORT}/json`

let failures = 0
function check(label, ok, detail = '') {
  const mark = ok ? 'PASS' : 'FAIL'
  if (!ok) failures += 1
  console.log(`  [${mark}] ${label}${detail ? ` — ${detail}` : ''}`)
}

async function main() {
  console.log('=== dsh-voice-runtime 麦克风权限错误态验证 ===\n')

  const targets = await (await fetch(CDP_URL)).json().catch(() => null)
  const page = targets?.find((t) => t.type === 'page')
  if (!page) {
    console.log('  [SKIP] DSH Desktop 未运行（需要 --remote-debugging-port=9222）')
    process.exit(0)
  }

  const ws = new WebSocket(page.webSocketDebuggerUrl)
  let seq = 0
  const pending = new Map()
  const consoleLogs = []
  function send(method, params) {
    return new Promise((resolve) => {
      const mid = ++seq
      pending.set(mid, resolve)
      ws.send(JSON.stringify({ id: mid, method, params }))
    })
  }
  ws.onmessage = (ev) => {
    const msg = JSON.parse(ev.data)
    if (msg.method === 'Runtime.consoleAPICalled') {
      consoleLogs.push(msg.params.args.map((a) => a.value ?? a.description).join(' ').slice(0, 200))
    }
    if (msg.id && pending.has(msg.id)) { pending.get(msg.id)(msg.result); pending.delete(msg.id) }
  }
  await new Promise((r) => { ws.onopen = r })
  await send('Runtime.enable', {})
  await new Promise((r) => setTimeout(r, 1500))

  const evalJs = async (expr) => {
    const res = await send('Runtime.evaluate', { expression: expr, returnByValue: true, awaitPromise: true, timeout: 8000 })
    return res.result?.value
  }

  // 确保按钮存在
  const hasBtn = await evalJs(`(() => !!document.querySelector('.vrt-btn'))()`)
  check('语音按钮存在', hasBtn === true)

  // ── 场景 1：host-denied ───────────────────────────────────────────
  console.log('\n场景 1: host-denied (permissions.query → denied)')
  await evalJs(`(() => {
    const err = new Error('Permission denied')
    err.name = 'NotAllowedError'
    Object.defineProperty(navigator.mediaDevices, 'getUserMedia', { value: async () => { throw err }, configurable: true })
    Object.defineProperty(navigator, 'permissions', { value: { query: async () => ({ state: 'denied' }) }, configurable: true })
    return 'mocked'
  })()`)
  await evalJs(`(() => { document.querySelector('.vrt-btn').click(); return 'clicked' })()`)
  await new Promise((r) => setTimeout(r, 800))
  const hostDenied = await evalJs(`(() => {
    const btn = document.querySelector('.vrt-btn')
    return JSON.stringify({ error: btn?.getAttribute('data-error'), title: btn?.getAttribute('title') })
  })()`)
  const hd = JSON.parse(hostDenied)
  check('按钮进入错误态 (data-error=true)', hd.error === 'true', hd.error)
  check('host-denied 提示', (hd.title || '').includes('Microphone access denied by DSH Desktop host'), hd.title)
  check('console 记录 host-denied', consoleLogs.some((l) => l.includes('host-denied')))

  // ── 场景 2：user-denied ───────────────────────────────────────────
  console.log('\n场景 2: user-denied (permissions.query → prompt)')
  await evalJs(`(() => {
    Object.defineProperty(navigator, 'permissions', { value: { query: async () => ({ state: 'prompt' }) }, configurable: true })
    return 'mocked'
  })()`)
  await evalJs(`(() => { document.querySelector('.vrt-btn').click(); return 'clicked' })()`)
  await new Promise((r) => setTimeout(r, 800))
  const userDenied = await evalJs(`(() => {
    const btn = document.querySelector('.vrt-btn')
    return JSON.stringify({ error: btn?.getAttribute('data-error'), title: btn?.getAttribute('title') })
  })()`)
  const ud = JSON.parse(userDenied)
  check('按钮进入错误态 (data-error=true)', ud.error === 'true', ud.error)
  check('user-denied 提示', (ud.title || '').includes('please allow microphone'), ud.title)
  check('console 记录 user-denied', consoleLogs.some((l) => l.includes('user-denied')))

  // ── 场景 3：browser-denied ────────────────────────────────────────
  console.log('\n场景 3: browser-denied (getUserMedia 缺失)')
  await evalJs(`(() => {
    Object.defineProperty(navigator.mediaDevices, 'getUserMedia', { value: undefined, configurable: true })
    return 'mocked'
  })()`)
  await evalJs(`(() => { document.querySelector('.vrt-btn').click(); return 'clicked' })()`)
  await new Promise((r) => setTimeout(r, 800))
  const browserDenied = await evalJs(`(() => {
    const btn = document.querySelector('.vrt-btn')
    return JSON.stringify({ error: btn?.getAttribute('data-error'), title: btn?.getAttribute('title') })
  })()`)
  const bd = JSON.parse(browserDenied)
  check('按钮进入错误态 (data-error=true)', bd.error === 'true', bd.error)
  check('browser-denied 提示', (bd.title || '').includes('Microphone unavailable'), bd.title)
  check('console 记录 browser-denied', consoleLogs.some((l) => l.includes('browser-denied')))

  // ── 自动恢复：3s 后回到 idle ──────────────────────────────────────
  console.log('\n恢复检查: 错误态 3s 后自动回到 idle')
  await new Promise((r) => setTimeout(r, 2800))
  const restored = await evalJs(`(() => {
    const btn = document.querySelector('.vrt-btn')
    return JSON.stringify({ error: btn?.getAttribute('data-error'), title: btn?.getAttribute('title') })
  })()`)
  const rs = JSON.parse(restored)
  check('按钮恢复 idle (data-error 移除)', rs.error !== 'true', rs.error)
  check('标题恢复「语音输入」', rs.title === '语音输入', rs.title)

  console.log(`\n=== 结果: ${failures === 0 ? '全部通过' : failures + ' 项失败'} ===`)
  ws.close()
  process.exit(failures === 0 ? 0 : 1)
}

main().catch((err) => {
  console.error('测试异常:', err.message)
  process.exit(1)
})
