export type ScheduledRehearsal = {
  id: string
  sceneId: string
  act: number
  scene: string
  date: string
  startTime: string
  endTime: string
  room?: string | null
  origin?: 'manual' | 'solver' | 'imported'
  cast: {
    character: string
    performer: string
  }[]
}
