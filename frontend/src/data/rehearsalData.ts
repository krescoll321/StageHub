export type CastMember = {
  character: string
  performer: string
}

export type RehearsalScene = {
  id: string
  act: number
  scene: string
  cast: CastMember[]
}

export type PerformerConflict = {
  performer: string
  date: string
  startTime: string
  endTime: string
}
