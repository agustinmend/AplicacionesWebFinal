import { act, cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import { ApiError } from '../api/ApiError'
import ProductsPage from './ProductsPage'

const mocks = vi.hoisted(() => ({ session: {}, list: vi.fn(), categories: vi.fn(), branches: vi.fn(), create: vi.fn(), update: vi.fn(), status: vi.fn(), calculate: vi.fn() }))
vi.mock('../auth/SessionProvider', () => ({ useSession: () => mocks.session }))
vi.mock('../api/flask', () => ({ flaskApi: {
  getProducts: (...args) => mocks.list(...args), getCategories: (...args) => mocks.categories(...args),
  getBranches: (...args) => mocks.branches(...args),
  createProduct: (...args) => mocks.create(...args), updateProduct: (...args) => mocks.update(...args),
  updateProductStatus: (...args) => mocks.status(...args), calculatePrice: (...args) => mocks.calculate(...args),
} }))

const product = { id: 1, name: 'Montura clásica', category_id: 1, category_name: 'Monturas', cost: '200.00', sale_price: '260.00', is_active: true, tracks_stock: true }
const price = { cost: '200.00', suggested_price: '260.00', sale_price: '260.00', estimated_profit: '60.00', below_cost: false }
const page = (items = [product], pagination = {}) => ({ items, pagination: { page: 1, limit: 20, total: items.length, total_pages: items.length ? 1 : 0, ...pagination } })

beforeEach(() => {
  vi.resetAllMocks()
  mocks.session = { permissions: ['read:products', 'create:products', 'update:products', 'update:prices', 'read:costs'], getAccessToken: vi.fn().mockResolvedValue('access-token') }
  mocks.list.mockResolvedValue(page())
  mocks.categories.mockResolvedValue([{ id: 1, name: 'Monturas' }, { id: 2, name: 'Servicios' }])
  mocks.create.mockResolvedValue(product)
  mocks.update.mockResolvedValue(product)
  mocks.status.mockResolvedValue({ ...product, is_active: false })
  mocks.calculate.mockResolvedValue(price)
})
afterEach(() => { cleanup(); vi.useRealTimers() })

it('consulta con token y ofrece filtros, paginación y orden en el servidor', async () => {
  mocks.list.mockImplementation(async query => page([product], { page: query.page, total: 40, total_pages: 2 }))
  render(<ProductsPage />)
  expect(screen.getByText('Cargando productos…')).toBeTruthy()
  await screen.findByText('Montura clásica')
  expect(mocks.list.mock.lastCall[1]).toBe('access-token')
  fireEvent.click(screen.getByRole('button', { name: 'Siguiente' }))
  await screen.findByText(/Página 2 de/)
  for (const [label, value, field] of [['Categoría', '2', 'category_id'], ['Estado', 'false', 'is_active'], ['Ordenar por', 'sale_price', 'sort_by'], ['Dirección', 'desc', 'sort_order'], ['Resultados por página', '50', 'limit']]) {
    fireEvent.change(screen.getByLabelText(label), { target: { value } })
    await waitFor(() => expect(mocks.list.mock.lastCall[0]).toMatchObject({ [field]: field === 'limit' ? 50 : value, page: 1 }))
  }
})

it('recepción solo consulta sin costos, ganancias, estado ni acciones de gestión', async () => {
  mocks.session.permissions = ['read:products']
  render(<ProductsPage />)
  await screen.findByText('Montura clásica')
  expect(screen.queryByText('200.00')).toBeNull()
  expect(screen.queryByText(/Costo interno/)).toBeNull()
  expect(screen.queryByText(/Ganancia estimada/)).toBeNull()
  expect(screen.queryByRole('button', { name: 'Registrar producto' })).toBeNull()
  expect(screen.queryByRole('button', { name: 'Editar Montura clásica' })).toBeNull()
  expect(screen.queryByLabelText('Estado')).toBeNull()
  expect(screen.queryByText(/existencias/i)).toBeNull()
})

it('distingue lista vacía de filtros sin coincidencias y permite reintentar', async () => {
  mocks.list.mockRejectedValueOnce(new ApiError('Sin conexión.')).mockResolvedValue(page([]))
  render(<ProductsPage />)
  await screen.findByRole('alert')
  fireEvent.click(screen.getByRole('button', { name: 'Reintentar consulta' }))
  await screen.findByText('No hay productos registrados.')
  fireEvent.change(screen.getByRole('searchbox'), { target: { value: 'Nuevo' } })
  await screen.findByText('No se encontraron productos con estos filtros.')
})

it('cancela búsquedas antiguas e ignora sus respuestas', async () => {
  let finishOld
  mocks.list.mockImplementationOnce(() => new Promise(resolve => { finishOld = resolve })).mockResolvedValue(page([{ ...product, name: 'Nuevo resultado' }]))
  render(<ProductsPage />)
  await waitFor(() => expect(mocks.list).toHaveBeenCalledOnce())
  const signal = mocks.list.mock.calls[0][2]
  fireEvent.change(screen.getByRole('searchbox'), { target: { value: 'Nuevo' } })
  expect(signal.aborted).toBe(true)
  await screen.findByText('Nuevo resultado')
  await act(async () => finishOld(page()))
  expect(screen.queryByText('Montura clásica')).toBeNull()
})

it('el formulario integra las tres estrategias consultando el backend', async () => {
  render(<ProductsPage />)
  await screen.findByText('Montura clásica')
  fireEvent.click(screen.getByRole('button', { name: 'Editar Montura clásica' }))
  fireEvent.click(screen.getByRole('button', { name: 'Calcular', exact: true }))
  await screen.findByText('Precio sugerido: Bs 260.00')
  expect(mocks.calculate.mock.lastCall.slice(0, 2)).toEqual([{ cost: '200.00', mode: 'percentage' }, 'access-token'])
  fireEvent.change(screen.getByLabelText('Modalidad'), { target: { value: 'fixed_profit' } })
  fireEvent.change(screen.getByLabelText('Ganancia fija (Bs)'), { target: { value: '50' } })
  fireEvent.click(screen.getByRole('button', { name: 'Calcular', exact: true }))
  await waitFor(() => expect(mocks.calculate.mock.lastCall[0]).toEqual({ cost: '200.00', mode: 'fixed_profit', value: '50' }))
  await screen.findByText('Precio calculado: Bs 260.00')
  fireEvent.change(screen.getByLabelText('Modalidad'), { target: { value: 'manual' } })
  fireEvent.change(screen.getByLabelText('Precio manual (Bs)'), { target: { value: '300' } })
  fireEvent.click(screen.getByRole('button', { name: 'Calcular', exact: true }))
  await waitFor(() => expect(mocks.calculate.mock.lastCall[0]).toEqual({ cost: '200.00', mode: 'manual', value: '300' }))
})

it('advierte pérdidas y permite guardar después de confirmarlas', async () => {
  mocks.calculate.mockResolvedValue({ ...price, sale_price: '150.00', estimated_profit: '-50.00', below_cost: true })
  render(<ProductsPage />)
  await screen.findByText('Montura clásica')
  fireEvent.click(screen.getByRole('button', { name: 'Editar Montura clásica' }))
  fireEvent.change(screen.getByLabelText('Precio de venta (Bs)'), { target: { value: '150' } })
  fireEvent.click(screen.getByRole('button', { name: 'Guardar producto' }))
  await screen.findByText('Advertencia: el precio es inferior al costo.')
  expect(mocks.update).not.toHaveBeenCalled()
  fireEvent.click(screen.getByLabelText('Confirmo guardar un precio inferior al costo'))
  fireEvent.click(screen.getByRole('button', { name: 'Guardar producto' }))
  await screen.findByText('Producto actualizado.')
  expect(mocks.update.mock.lastCall[1]).toMatchObject({ sale_price: '150' })
})

it('conserva los datos y errores por campo al fallar un registro', async () => {
  mocks.create.mockRejectedValueOnce(new ApiError('Datos inválidos.', 400, 'VALIDATION_ERROR', { name: 'Revisa el nombre.' }))
  render(<ProductsPage />)
  await screen.findByText('Montura clásica')
  fireEvent.click(screen.getByRole('button', { name: 'Registrar producto' }))
  fireEvent.change(screen.getByLabelText('Nombre'), { target: { value: 'Nuevo producto' } })
  fireEvent.change(screen.getByLabelText('Costo interno (Bs)'), { target: { value: '200' } })
  fireEvent.change(screen.getByLabelText('Precio de venta (Bs)'), { target: { value: '260' } })
  fireEvent.click(screen.getByRole('button', { name: 'Guardar producto' }))
  await screen.findByText('Revisa el nombre.')
  expect(screen.getByLabelText('Nombre').value).toBe('Nuevo producto')
  fireEvent.click(screen.getByRole('button', { name: 'Guardar producto' }))
  await screen.findByText('Producto registrado.')
})

it('un editor sin update:prices conserva los importes y no los envía', async () => {
  mocks.session.permissions = ['read:products', 'update:products']
  render(<ProductsPage />)
  await screen.findByText('Montura clásica')
  fireEvent.click(screen.getByRole('button', { name: 'Editar Montura clásica' }))
  expect(screen.queryByLabelText('Costo interno (Bs)')).toBeNull()
  expect(screen.getByLabelText('Precio de venta (Bs)').disabled).toBe(true)
  expect(screen.queryByRole('button', { name: 'Calcular', exact: true })).toBeNull()
  fireEvent.click(screen.getByRole('button', { name: 'Guardar producto' }))
  await screen.findByText('Producto actualizado.')
  expect(mocks.update.mock.lastCall[1]).not.toHaveProperty('cost')
  expect(mocks.update.mock.lastCall[1]).not.toHaveProperty('sale_price')
})

it('desactiva y reactiva con el endpoint específico y refresca el listado', async () => {
  mocks.list.mockResolvedValueOnce(page()).mockResolvedValue(page([{ ...product, is_active: false }]))
  render(<ProductsPage />)
  await screen.findByText('Montura clásica')
  fireEvent.click(screen.getByRole('button', { name: 'Desactivar Montura clásica' }))
  await screen.findByText('Producto desactivado.')
  expect(mocks.status.mock.lastCall.slice(0, 3)).toEqual([1, false, 'access-token'])
  fireEvent.click(await screen.findByRole('button', { name: 'Reactivar Montura clásica' }))
  await screen.findByText('Producto reactivado.')
  expect(mocks.status.mock.lastCall[1]).toBe(true)
})

it('cancela el cálculo al salir y evita guardados simultáneos', async () => {
  mocks.calculate.mockReturnValue(new Promise(() => {}))
  const view = render(<ProductsPage />)
  await screen.findByText('Montura clásica')
  fireEvent.click(screen.getByRole('button', { name: 'Editar Montura clásica' }))
  const form = screen.getByRole('form', { name: 'Editar producto' })
  fireEvent.submit(form)
  fireEvent.submit(form)
  await waitFor(() => expect(mocks.calculate).toHaveBeenCalledOnce())
  const signal = mocks.calculate.mock.lastCall[2]
  view.unmount()
  expect(signal.aborted).toBe(true)
  expect(mocks.update).not.toHaveBeenCalled()
})

it('muestra un reemplazo accesible cuando falla la URL de imagen', async () => {
  mocks.list.mockResolvedValue(page([{ ...product, image_url: 'https://example.test/missing.jpg' }]))
  render(<ProductsPage />)
  const image = await screen.findByRole('img', { name: 'Montura clásica' })
  fireEvent.error(image)
  expect(screen.getByRole('img', { name: 'Montura clásica: sin imagen' })).toBeTruthy()
})

it('recepción consulta disponibilidad por sucursal, cero real y productos sin stock', async () => {
  mocks.session.permissions = ['read:products', 'read:inventory']
  mocks.branches.mockResolvedValue([{ id: 1, name: 'Sucursal demo' }])
  mocks.list.mockImplementation(async query => page([{ ...product, tracks_stock: true, ...(query.branch_id ? { availability: { branch_id: 1, available_quantity: 0 } } : {}) }, { ...product, id: 2, name: 'Servicio', tracks_stock: false }]))
  render(<ProductsPage />)
  await screen.findByText('Montura clásica')
  fireEvent.change(screen.getByLabelText('Sucursal para disponibilidad'), { target: { value: '1' } })
  await waitFor(() => expect(mocks.list.mock.lastCall[0].branch_id).toBe('1'))
  expect(await screen.findByText('0')).toBeTruthy()
  expect(screen.getByText('No aplica')).toBeTruthy()
  expect(screen.queryByText('200.00')).toBeNull()
})
