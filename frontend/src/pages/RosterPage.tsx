import { rehearsalScenes } from '../data/rehearsalData'

function RosterPage() {
  const castMembers = rehearsalScenes.flatMap(
    (scene) => scene.cast
  )

  const uniqueCastMembers = castMembers.filter(
    (castMember, index, array) =>
      index ===
      array.findIndex(
        (member) =>
          member.performer === castMember.performer &&
          member.character === castMember.character
      )
  )

  return (
    <div>
      <h1>Cast Roster</h1>

      <p>
        View performers and their assigned characters.
      </p>

      <p>
        <strong>
          Total Cast Members: {uniqueCastMembers.length}
        </strong>
      </p>

      <table>
        <thead>
          <tr>
            <th>Performer</th>
            <th>Character</th>
          </tr>
        </thead>

        <tbody>
          {uniqueCastMembers.map((castMember) => (
            <tr
              key={`${castMember.performer}-${castMember.character}`}
            >
              <td>{castMember.performer}</td>
              <td>{castMember.character}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

export default RosterPage