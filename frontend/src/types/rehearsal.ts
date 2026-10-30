export type ScheduledRehearsal = {
  id: string
  sceneId: string
  act: number
  scene: string
  date: string
  startTime: string
  endTime: string
  cast: {
    character: string
    performer: string
  }[]
}
