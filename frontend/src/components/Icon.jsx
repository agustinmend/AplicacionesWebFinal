const paths = {
  arrow: 'M4 12h16m-6-6 6 6-6 6',
  chevron: 'm9 5 7 7-7 7',
  search: 'm21 21-5-5M18 10a8 8 0 1 1-16 0 8 8 0 0 1 16 0Z',
  glasses: 'M2 12h2m16 0h2M10 12h4M4 11l1-5h3m12 5-1-5h-3M10 13a4 4 0 1 1-8 0 4 4 0 0 1 8 0Zm12 0a4 4 0 1 1-8 0 4 4 0 0 1 8 0Z',
  users: 'M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2m20 0v-2a4 4 0 0 0-3-3.87M16 3.13a4 4 0 0 1 0 7.75M13 7a4 4 0 1 1-8 0 4 4 0 0 1 8 0Z',
  orders: 'M8 3H5a2 2 0 0 0-2 2v15a1 1 0 0 0 1 1h16a1 1 0 0 0 1-1V5a2 2 0 0 0-2-2h-3M8 2h8v4H8zM7 11h10M7 16h6',
  box: 'm3 6 9-4 9 4v12l-9 4-9-4V6Zm0 0 9 4 9-4M12 10v12M7 4l10 4',
  eye: 'M2 12s3-7 10-7 10 7 10 7-3 7-10 7S2 12 2 12Zm13 0a3 3 0 1 1-6 0 3 3 0 0 1 6 0Z',
  tag: 'M20 13 11 22 2 13V2h11l9 9-2 2ZM7 7h.01',
  chart: 'M3 3v18h18M7 15V9m5 6V5m5 10v-4',
  cash: 'M2 5h20v14H2V5Zm0 5a5 5 0 0 0 5-5m10 0a5 5 0 0 0 5 5M2 14a5 5 0 0 1 5 5m10 0a5 5 0 0 1 5-5m-7-2a3 3 0 1 1-6 0 3 3 0 0 1 6 0Z',
  settings: 'M4 7h16M4 17h16M8 4v6m8 4v6',
  user: 'M20 21v-2a6 6 0 0 0-6-6h-4a6 6 0 0 0-6 6v2M16 6a4 4 0 1 1-8 0 4 4 0 0 1 8 0Z',
  logout: 'M9 4H4v16h5m5-12 4 4-4 4m-5-4h13',
  menu: 'M4 6h16M4 12h16M4 18h16',
  close: 'm6 6 12 12M6 18 18 6',
}

export default function Icon({ name, className = '' }) {
  return <svg className={className} width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true" focusable="false"><path d={paths[name] || paths.glasses} /></svg>
}
