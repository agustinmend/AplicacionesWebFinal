const measurements = [['sphere', 'Esfera'], ['cylinder', 'Cilindro'], ['axis', 'Eje'], ['addition', 'Adición'], ['pupillary_distance', 'Distancia pupilar']]

export default function PrescriptionMeasures({ prescription }) {
  return <div className="management-page__table-container"><table className="management-page__table">
    <caption>Medidas de la graduación #{prescription.id}</caption>
    <thead><tr><th scope="col">Ojo</th>{measurements.map(([field, label]) => <th scope="col" key={field}>{label}</th>)}</tr></thead>
    <tbody>{[['right', 'Derecho'], ['left', 'Izquierdo']].map(([eye, label]) => <tr key={eye}><th scope="row">{label}</th>{measurements.map(([field]) => <td key={field}>{prescription[`${eye}_${field}`] ?? 'Sin registro'}</td>)}</tr>)}</tbody>
  </table></div>
}
