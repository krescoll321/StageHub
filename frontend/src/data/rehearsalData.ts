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

export const rehearsalScenes: RehearsalScene[] = [
  {
    id: '1.1',
    act: 1,
    scene: 'Scene 1',
    cast: [
      {
        character: 'Evan Hansen',
        performer: 'Test Performer 1'
      },
      {
        character: 'Heidi Hansen',
        performer: 'Test Performer 2'
      }
    ]
  },
  {
    id: '1.2',
    act: 1,
    scene: 'Scene 2',
    cast: [
      {
        character: 'Evan Hansen',
        performer: 'Test Performer 1'
      },
      {
        character: 'Connor Murphy',
        performer: 'Test Performer 3'
      }
    ]
  },
  {
    id: '2.1',
    act: 2,
    scene: 'Scene 1',
    cast: [
      {
        character: 'Evan Hansen',
        performer: 'Test Performer 1'
      },
      {
        character: 'Zoe Murphy',
        performer: 'Test Performer 4'
      }
    ]
  }
]

export type PerformerConflict = {
  performer: string
  date: string
  startTime: string
  endTime: string 
}

export const performerConflicts : PerformerConflict[] = [
  {
    performer: 'Test Performer 1',
    date: '2026-10-05',
    startTime: '18:00',
    endTime: '20:00'
  },
  {
    performer: 'Test Performer 2',
    date: '2026-10-06',
    startTime: '17:00',
    endTime: '19:00'
  }

]