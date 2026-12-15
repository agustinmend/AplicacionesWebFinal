# Modelo de caja — SPEC-010

Migración Django 0012_create_cash_expenses_and_closings, dependiente de 0011.
Crea únicamente content.cash_expenses y content.cash_closings. Los modelos Django
Payment/Order/Branch/User se reutilizan; Flask no añade modelos de caja.

| cash_expenses: seis campos | Tipo / restricción |
|---|---|
| id | BIGINT PK |
| branch_id | BIGINT FK branches, PROTECT |
| amount | NUMERIC(12,2), >0 |
| description | TEXT NOT NULL |
| created_by_id | BIGINT FK users, PROTECT |
| created_at | TIMESTAMPTZ del backend |

| cash_closings: 13 campos | Tipo / restricción |
|---|---|
| id | BIGINT PK |
| branch_id | BIGINT FK branches, PROTECT |
| closing_date | DATE, NOT NULL |
| opening_amount | NUMERIC(12,2), >=0 |
| cash_income | NUMERIC(12,2), >=0 |
| cash_expenses | NUMERIC(12,2), >=0 |
| cash_refunds | NUMERIC(12,2), >=0 |
| qr_income | NUMERIC(12,2), >=0 |
| qr_refunds | NUMERIC(12,2), >=0 |
| counted_amount | NUMERIC(12,2), >=0 |
| observations | TEXT nullable |
| closed_by_id | BIGINT FK users, PROTECT |
| created_at | TIMESTAMPTZ del backend |

UNIQUE cash_closing_branch_date sobre (branch_id, closing_date). CHECK de egreso
positivo y de los siete importes del cierre no negativos. No se guarda esperado,
diferencia, net_cash/net_qr ni estado del cierre. Son cálculos sobre sus campos.

Índices nuevos: expenses(branch_id,created_at,id), expenses(created_at,id),
closings(closing_date,id), más las FK y el índice de la restricción única. Payment
agrega (created_at,id), sin nuevos campos, para los intervalos de transacciones.
Se conserva (order_id,created_at,id) y los índices de sucursal de Order.

No se crean tablas de movimientos, aperturas, turnos, categorías de gastos,
reaperturas o conciliación. No se duplican pagos/reembolsos. Los registros de cierre
conservan sus agregados históricos; una consulta actual no reescribe esos campos.

Las consultas están preparadas con filtros/orden/agregados SQL y paginación; no se
afirma un benchmark de 100.000 filas ni se generaron datos sintéticos definitivos.
