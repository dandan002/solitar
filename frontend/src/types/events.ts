export interface StatusEvent {
  state: 'transcribing' | 'generating' | 'synthesizing'
}

export interface TranscriptEvent {
  text: string
}

export interface TokenEvent {
  text: string
}

export interface ThinkingEvent {
  text: string
}

export interface FinalEvent {
  text: string
  audioUrl: string | null
}

export interface ErrorEvent {
  message: string
  recoverable: boolean
}

export interface CreateTurnResponse {
  turnId: string
}
