import type { AudioOutput, AudioChunk, TTSSynthesizeOptions } from '../provider.ts'

export declare class MockStreamingTTSProvider {
  readonly id: string
  readonly displayName: string
  constructor(options?: {
    id?: string
    chunkCount?: number
    delayMs?: number
    chunkSize?: number
  })
  synthesize(text: string, options?: TTSSynthesizeOptions): Promise<AudioOutput>
  synthesizeStream(text: string, options?: TTSSynthesizeOptions): AsyncIterable<AudioChunk>
  cancel(): void
}
