import { useSession } from '../auth/SessionProvider'
import './RolePage.css'

export default function RolePage({ title }) {
  const { profile } = useSession()
  return <main className="role-page">
    <h1 className="role-page__title">{title}</h1>
    <p className="role-page__welcome">Bienvenido, {profile.full_name}.</p>
    <p className="role-page__description">Esta es la interfaz inicial de tu rol.</p>
  </main>
}
