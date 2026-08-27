import type { DataRow } from '../types'

function visibleValue(value: unknown): string {
  if (typeof value === 'number') {
    return value.toLocaleString('fr-FR', { maximumFractionDigits: 2 })
  }
  if (typeof value === 'string') return value
  if (value === null || value === undefined) return '—'
  return JSON.stringify(value)
}

function humanize(key: string): string {
  return key
    .replace(/([a-z])([A-Z])/g, '$1 $2')
    .replace(/^./, (letter) => letter.toUpperCase())
}

export function DataTable({ rows }: { rows: DataRow[] }) {
  const columns = Array.from(new Set(rows.flatMap((row) => Object.keys(row)))).filter(
    (key) =>
      !Array.isArray(Reflect.get(rows[0] ?? {}, key)) &&
      typeof Reflect.get(rows[0] ?? {}, key) !== 'object',
  )

  return (
    <details className="mt-8 border-t border-line pt-5">
      <summary className="w-fit cursor-pointer rounded-control font-bold text-atlas-deep underline decoration-line underline-offset-4 hover:decoration-atlas">
        Consulter les données du graphique
      </summary>
      <div className="mt-4 max-h-96 overflow-auto rounded-control border border-line">
        <table className="w-full min-w-[640px] border-collapse text-left text-sm">
          <caption className="sr-only">Données utilisées pour construire le graphique</caption>
          <thead className="sticky top-0 bg-paper text-ink">
            <tr>
              {columns.map((column) => (
                <th key={column} scope="col" className="border-b border-line px-4 py-3 font-bold">
                  {humanize(column)}
                </th>
              ))}
            </tr>
          </thead>
          <tbody className="divide-y divide-line bg-white">
            {rows.map((row, rowIndex) => (
              <tr key={rowIndex}>
                {columns.map((column) => (
                  <td key={column} className="whitespace-nowrap px-4 py-3 text-muted">
                    {visibleValue(Reflect.get(row, column))}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </details>
  )
}
