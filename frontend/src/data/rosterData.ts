
import type { RosterMember } from '../types/roster'

export const initialRoster: RosterMember[] = [
  {
    id: '1',
    performer: 'Test Performer 1',
    character: 'Evan Hansen',
    sceneIds: ['1.1', '1.2', '2.1']
  },
  {
    id: '2',
    performer: 'Test Performer 2',
    character: 'Heidi Hansen',
    sceneIds: ['1.1']
  },
  {
    id: '3',
    performer: 'Test Performer 3',
    character: 'Connor Murphy',
    sceneIds: ['1.2']
  },
  {
    id: '4',
    performer: 'Test Performer 4',
    character: 'Zoe Murphy',
    sceneIds: ['2.1']
  }
]
