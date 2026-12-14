import { Route, Routes } from 'react-router-dom'
import HomePage from './pages/HomePage'
import SessionNavigation from './components/SessionNavigation'
import RequireRole from './auth/RequireRole'
import { rolePages } from './auth/roles'
import RolePage from './pages/RolePage'
import NotFoundPage from './pages/NotFoundPage'

export default function App() {
  return (
    <>
    <SessionNavigation />
    <Routes>
      <Route path="/" element={<HomePage />} />
      {rolePages.map(page => (
        <Route key={page.role} path={page.path} element={
          <RequireRole role={page.role}><RolePage title={page.title} /></RequireRole>
        } />
      ))}
      <Route path="*" element={<NotFoundPage />} />
    </Routes>
    </>
  )
}
