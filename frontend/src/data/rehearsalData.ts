export type CastMember = {
  character: string
  performer: string
}

export type RehearsalScene = {
  id: string
  sceneUuid?: string
  act: number
  scene: string
  pageStart?: number | null
  pageEnd?: number | null
  estMinutes?: number | null
  sortOrder?: number
  cast: CastMember[]
}

export type PerformerConflict = {
  performer: string
  date: string
  startTime: string
  endTime: string
}
