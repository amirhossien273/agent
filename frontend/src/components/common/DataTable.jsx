export function DataTable({ columns, rows, render }) {
  return (
    <div className="card table-card app-table">
      <table role="table">
        <thead role="rowgroup">
          <tr role="row">
            {columns.map((column) => (
              <th key={column} scope="col" role="columnheader">
                {column}
              </th>
            ))}
          </tr>
        </thead>
        <tbody role="rowgroup">
          {rows.map((row, index) => (
            <tr key={row.id || row.model || index} role="row">
              {render(row).map((cell, cellIndex) => (
                <td key={cellIndex} role="cell">
                  <span className="app-table-field" aria-hidden>
                    {columns[cellIndex]}
                  </span>
                  <div className="app-table-value">{cell}</div>
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
