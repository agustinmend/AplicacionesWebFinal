import { useSession } from '../auth/SessionProvider'
import { Link } from 'react-router-dom'
import { personalLinks, workspaceGroups } from '../components/navigation'
import Icon from '../components/Icon'
import './RolePage.css'

export default function RolePage({ title }) {
  const { profile, permissions } = useSession()
  const links = [...workspaceGroups.flatMap(group => group.items), ...personalLinks].filter(item => permissions.includes(item.permission))
  return <main className="role-page">
    <p className="role-page__eyebrow">Tu espacio en Óptica Río</p>
    <h1 className="role-page__title">{title}</h1>
    <p className="role-page__welcome">Bienvenido, {profile.full_name}.</p>
    <p className="role-page__description">Accede a las opciones disponibles para tu cuenta.</p>
    <nav className="role-page__shortcuts" aria-label={`Opciones de ${title}`}>
      {links.map(item => <Link className="role-page__shortcut" to={item.path} key={item.path}><Icon className="role-page__icon" name={item.icon} /><div><h2>{item.label}</h2><p>{item.description}</p></div><Icon className="role-page__arrow" name="arrow" /></Link>)}
    </nav>
  </main>
}
