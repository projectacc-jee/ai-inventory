export default function SimulationTimeline({ entries }) {
  return (
    <div className="p-3 border rounded bg-white dark:bg-transparent">
      <h4 className="font-semibold">Timeline</h4>
      <div className="mt-2 text-sm space-y-2 max-h-64 overflow-auto">
        {entries.length === 0 ? (
          <div className="text-gray-500">No events yet. Run the simulation to see timeline.</div>
        ) : (
          entries.map((e, i) => (
            <div key={i} className="text-xs">
              <div className="font-medium">Day {e.day}: {e.title}</div>
              <div className="text-gray-600 dark:text-gray-400">{e.detail}</div>
            </div>
          ))
        )}
      </div>
    </div>
  )
}