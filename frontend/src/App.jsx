import { Route, Routes } from 'react-router-dom'
import HomePage from './pages/HomePage'
import SessionNavigation from './components/SessionNavigation'
import RequireAccess from './auth/RequireAccess'
import { rolePages } from './auth/roles'
import RolePage from './pages/RolePage'
import NotFoundPage from './pages/NotFoundPage'
import CustomersPage from './pages/CustomersPage'
import ProductsPage from './pages/ProductsPage'
import CommercialPoliciesPage from './pages/CommercialPoliciesPage'
import PromotionsPage from './pages/PromotionsPage'
import InventoryPage from './pages/InventoryPage'
import PrescriptionsPage from './pages/PrescriptionsPage'
import OrdersPage from './pages/OrdersPage'
import CashPage from './pages/CashPage'
import ProfitsReportPage from './pages/ProfitsReportPage'
import InventoryReportPage from './pages/InventoryReportPage'
import FinancialReportPage from './pages/FinancialReportPage'
import CatalogPage from './pages/CatalogPage'
import MyPrescriptionsPage from './pages/MyPrescriptionsPage'
import MyOrdersPage from './pages/MyOrdersPage'
import OrderRequestPage from './pages/OrderRequestPage'

export default function App() {
  return (
    <>
    <SessionNavigation />
    <Routes>
      <Route path="/" element={<HomePage />} />
      <Route path="/catalogo" element={<CatalogPage />} />
      <Route path="/mis-graduaciones" element={<RequireAccess permission="read:own-prescriptions"><MyPrescriptionsPage /></RequireAccess>} />
      <Route path="/mis-pedidos" element={<RequireAccess permission="read:own-orders"><MyOrdersPage /></RequireAccess>} />
      <Route path="/solicitar-pedido" element={<RequireAccess permission="create:own-orders"><OrderRequestPage /></RequireAccess>} />
      {rolePages.map(page => (
        <Route key={page.role} path={page.path} element={
          <RequireAccess role={page.role}><RolePage title={page.title} /></RequireAccess>
        } />
      ))}
      <Route path="/clientes" element={<RequireAccess permission="read:customers"><CustomersPage /></RequireAccess>} />
      <Route path="/productos" element={<RequireAccess permission="read:products"><ProductsPage /></RequireAccess>} />
      <Route path="/politicas-comerciales" element={<RequireAccess permission="read:policies"><CommercialPoliciesPage /></RequireAccess>} />
      <Route path="/promociones" element={<RequireAccess permission="read:promotions"><PromotionsPage /></RequireAccess>} />
      <Route path="/inventario" element={<RequireAccess permission="read:inventory"><InventoryPage /></RequireAccess>} />
      <Route path="/graduaciones" element={<RequireAccess permission="read:prescriptions"><PrescriptionsPage /></RequireAccess>} />
      <Route path="/pedidos" element={<RequireAccess permission="read:orders"><OrdersPage /></RequireAccess>} />
      <Route path="/caja" element={<RequireAccess permission="read:cash"><CashPage /></RequireAccess>} />
      <Route path="/reportes/utilidades" element={<RequireAccess permission="read:profits"><ProfitsReportPage /></RequireAccess>} />
      <Route path="/reportes/inventario" element={<RequireAccess permission="read:inventory-report"><InventoryReportPage /></RequireAccess>} />
      <Route path="/reportes/finanzas" element={<RequireAccess permission="read:financial-report"><FinancialReportPage /></RequireAccess>} />
      <Route path="*" element={<NotFoundPage />} />
    </Routes>
    </>
  )
}
