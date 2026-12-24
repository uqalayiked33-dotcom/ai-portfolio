# dsh-voice-runtime

Voice interaction runtime plugin for [DeepSeek Harness](https://github.com/deepseek-ai/dsh) (DSH).

Speak into the chat composer, get your words transcribed locally (Faster Whisper)
and dropped straight into the input box — no cloud ASR needed.

## Features

- **Native Voice Input** — a voice button is injected into the chat composer's right
  action area (`conversation.input.right`); no configuration needed
- **Host-side recording** — audio is captured by the *host* process (Node →
  macOS AVFoundation), not the browser. This works around DSH Desktop's Electron
  host, which only grants clipboard permissions and **rejects the browser `media`
  permission** that `getUserMedia` needs.
- **Local ASR** — offline speech-to-text with Faster Whisper (faster-whisper / CTranslate2)
- **Agent Bridge** — recognized text is routed into the input box via `inputActions.setDraft()`
- **`/voice` command** — a slash command entry point for a full record → transcribe → reply loop
- **Provider system** — swappable ASR / TTS / Microphone / Speaker / VAD providers
- **State machine** — `IDLE → LISTENING → PROCESSING → SPEAKING → IDLE`
- **TTS Manager** — priority-based fallback across multiple TTS providers

## How it works

```
DSH Desktop chat composer
    │
    ▼
Voice Button (conversation.input.right slot)
    │  click → voiceRpc.recordStart()      (host starts recording)
    │  click again → voiceRpc.recordStop() (host stops + transcribes)
    ▼
ctx.remote.voiceRpc.*  (Typert RPC)
    │
    ▼
Host: Swift/AVFoundation mic capture → Faster Whisper (local, offline)
    │
    ▼
Recognized text → inputActions.setDraft() → ready to send
```

## Installation

```bash
# From npm (recommended)
dsh plugin --profile web add dsh-voice-runtime

# Or from a local path during development
dsh plugin --profile web add /path/to/dsh-voice-runtime
```

After install, restart DSH Desktop. The voice button appears automatically in the
chat input area.

## Requirements

- DeepSeek Harness v0.1 (DSH Desktop) running the `web` profile
- **macOS** with Xcode Command Line Tools (provides `swift` for host-side capture)
- A working microphone
- For real speech recognition: a Python venv with `faster-whisper` at
  `~/.cache/dsh-faster-whisper-venv` and models under `~/.cache/dsh-whisper-models`
  (see `providers/asr/faster-whisper/`). The plugin auto-creates these on first use
  in a real DSH host.

### macOS microphone permission

Because capture runs in the host process (`swift mic_record.swift`), the **macOS
system** prompt — not the browser — asks for microphone access on the first run.
Approve it for the terminal / process that launched DSH Desktop. If it was denied,
re-enable it in **System Settings → Privacy & Security → Microphone**.

## Dependencies

Peer dependencies provided by DSH Desktop at runtime:

- `@deepseek-ai/cordis` — Cordis plugin framework
- `@deepseek-ai/dsh-llm` — Agent message creation

This plugin also depends on `zod` (Typert RPC codec).

## Provider System

All providers sit behind abstract interfaces and can be swapped at runtime:

| Provider   | Interface            | Implementations                    |
|------------|----------------------|------------------------------------|
| ASR        | `ASRProvider`        | MockASR, FasterWhisper             |
| TTS        | `TTSProvider`        | MockTTS, EdgeTTS, LocalTTS (macOS say) |
| Microphone | `MicrophoneProvider` | MockMic, BrowserMic, **NativeMic (host)** |
| Speaker    | `SpeakerProvider`    | MockSpeaker, BrowserSpeaker        |
| VAD        | `VADProvider`        | MockVAD                            |

## Host RPC surface

The client calls these methods on `ctx.remote.voiceRpc.*`:

- `recognize({ wavBase64, language? })` → `{ text, provider, confidence? }`
- `recordStart()` → `{ started, recordingId?, error? }`
- `recordStop({ language? })` → `{ text, provider, confidence?, error? }`
- `recordCancel()` → `{ cancelled }`

## Publish & DSH Plugin Market

This plugin is designed to be distributed as an **npm package** and listed in the
DSH plugin market (`dshmarket`).

```bash
# 1. Bump version + build check
npm version patch
npm run check

# 2. Publish to npm
npm publish

# 3. Open a PR adding one entry to the curated registry
#    https://github.com/awesome-dsh-plugin/awesome-dsh-plugin
#    Entry:
#      name: dsh-voice-runtime
#      owner: uqalayiked33-dotcom
#      url: https://github.com/uqalayiked33-dotcom/dsh-voice-runtime
#      category: audio        # or "voice" / "assistant"
#      description: { en, zh }
#      npm: dsh-voice-runtime
#      install: dsh plugin --profile web add dsh-voice-runtime
```

The market loads its catalog from `awesome-dsh-plugin.com/plugins.json` (fetched
live, refreshed daily by CI), and only installs plugins whose source is listed in
that curated registry.

> Note: the market app repo itself is **not** the catalog — do not open plugin
> entry PRs against `dsh-market/dsh-market`. The registry lives in the
> `awesome-dsh-plugin/awesome-dsh-plugin` repo.

## Compatibility

Tested on:
- DeepSeek Harness v0.1 Developer Preview (DSH Desktop, macOS)

## Development Status

**Developer Preview** — API may change without notice.

## License

MIT
