import './ReportIndicators.css'

export default function ReportIndicators({ title, values, fields }) {
  return <section className="report-indicators" aria-label={title}><h2>{title}</h2><dl className="report-indicators__values">
    {fields.map(([field, label, type = 'money']) => <div className="report-indicators__value" key={field}><dt>{label}</dt><dd className={typeof values[field] === 'string' && values[field].startsWith('-') ? 'report-indicators__amount report-indicators__amount--negative' : 'report-indicators__amount'}>{values[field] === null ? 'No aplicable' : type === 'money' ? `Bs ${values[field]}` : type === 'percent' ? `${values[field]} %` : values[field]}</dd></div>)}
  </dl></section>
}
