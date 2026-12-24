import type { AudioInput, ASRResult, ASRTranscribeOptions, ASRStreamCallbacks } from '../provider.ts'

export interface StreamingASRStream {
  cancel(): void
}

export declare class MockStreamingASRProvider {
  readonly id: string
  readonly displayName: string
  constructor(options?: {
    id?: string
    sequence?: string[]
    delayMs?: number
  })
  transcribe(input: AudioInput, options?: ASRTranscribeOptions): Promise<ASRResult>
  transcribeStream(
    input: AudioInput,
    callbacks: ASRStreamCallbacks,
    options?: ASRTranscribeOptions,
  ): StreamingASRStream
}
