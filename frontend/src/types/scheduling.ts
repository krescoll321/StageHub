export type ConflictDetail = {
  id: string
  memberId: string
  performer: string
  date: string
  startTime: string
  endTime: string
  isHard: boolean
  note: string | null
}

export type ConflictInput = {
  memberId?: string | null
  date: string
  startTime: string
  endTime: string
  isHard: boolean
  note: string | null
}

export type RehearsalSlot = {
  id: string
  date: string
  startTime: string
  endTime: string
  room: string | null
}

export type RehearsalSlotInput = {
  date: string
  startTime: string
  endTime: string
  room: string | null
}

export type SceneInput = {
  sceneLabel: string
  title: string | null
  pageStart: number | null
  pageEnd: number | null
  estMinutes: number | null
  sortOrder: number | null
}
