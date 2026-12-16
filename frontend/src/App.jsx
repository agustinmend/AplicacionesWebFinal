import { Route, Routes } from 'react-router-dom'
import HomePage from './pages/HomePage'
import SessionNavigation from './components/SessionNavigation'
import RequireAccess from './auth/RequireAccess'
import { rolePages } from './auth/roles'
import RolePage from './pages/RolePage'
import NotFoundPage from './pages/NotFoundPage'
import CustomersPage from './pages/CustomersPage'

export default function App() {
  return (
    <>
    <SessionNavigation />
    <Routes>
      <Route path="/" element={<HomePage />} />
      {rolePages.map(page => (
        <Route key={page.role} path={page.path} element={
          <RequireAccess role={page.role}><RolePage title={page.title} /></RequireAccess>
        } />
      ))}
      <Route path="/clientes" element={<RequireAccess permission="read:customers"><CustomersPage /></RequireAccess>} />
      <Route path="*" element={<NotFoundPage />} />
    </Routes>
    </>
  )
}
