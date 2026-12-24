// Local shim for @deepseek-ai/dsh-llm
// Re-exports the real package when available (inside DSH host),
// falls back to a mock for standalone testing.
let realCreateUserMessage
try {
  const mod = await import('@deepseek-ai/dsh-llm')
  realCreateUserMessage = mod.createUserMessage
} catch {
  // standalone mode: provide mock
}

export const createUserMessage = realCreateUserMessage ?? function createUserMessage({ content, source }) {
  return {
    id: `msg-${Date.now()}-${Math.random().toString(36).slice(2, 8)}`,
    role: 'user',
    content,
    source,
  }
}
