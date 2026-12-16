from django.db import connection


def rows(sql, prefix):
    with connection.chunked_cursor() as cursor:
        cursor.execute(sql, [prefix + "%"])
        fields = [column[0] for column in cursor.description]
        while batch := cursor.fetchmany(1000):
            for row in batch:
                yield dict(zip(fields, row))


def orders(prefix):
    return rows("""
        WITH selected AS (
          SELECT o.* FROM content.orders o JOIN content.branches b ON b.id=o.branch_id WHERE b.name LIKE %s
        ), details AS (
          SELECT i.order_id, SUM(i.quantity*i.unit_price) subtotal,
            BOOL_OR(p.requires_manufacturing) custom
          FROM content.order_items i JOIN selected o ON o.id=i.order_id
          JOIN content.products p ON p.id=i.product_id GROUP BY i.order_id
        ), payments AS (
          SELECT p.order_id,
            SUM(CASE WHEN transaction_type='PAYMENT' THEN amount ELSE 0 END) paid,
            SUM(CASE WHEN transaction_type='REFUND' THEN amount ELSE 0 END) refunded,
            MIN(p.created_at) first_payment, MAX(p.created_at) last_payment, MIN(amount) smallest_payment
          FROM content.payments p JOIN selected o ON o.id=p.order_id GROUP BY p.order_id
        ), consumed AS (
          SELECT i.order_id, SUM(m.quantity*m.unit_cost) consumed_cost
          FROM content.inventory_movements m JOIN content.order_items i ON i.id=m.order_item_id
          JOIN selected o ON o.id=i.order_id WHERE m.movement_type='EXIT' GROUP BY i.order_id
        )
        SELECT o.*, c.created_at customer_created, c.user_id customer_user, d.subtotal, d.custom,
          COALESCE(p.paid,0) paid, COALESCE(p.refunded,0) refunded, p.first_payment, p.last_payment, p.smallest_payment,
          COALESCE(x.consumed_cost,0) consumed_cost,
          r.discount_type, r.discount_value, r.starts_at promotion_start, r.ends_at promotion_end, r.is_active promotion_active
        FROM selected o JOIN content.customers c ON c.id=o.customer_id
        LEFT JOIN details d ON d.order_id=o.id LEFT JOIN payments p ON p.order_id=o.id
        LEFT JOIN consumed x ON x.order_id=o.id LEFT JOIN content.promotions r ON r.id=o.promotion_id
        ORDER BY o.id
    """, prefix)


def items(prefix):
    return rows("""
        SELECT i.id, i.quantity, i.unit_cost, i.unit_price, i.product_id, i.prescription_id,
          o.customer_id, o.branch_id, o.created_at order_created, o.status,
          p.tracks_stock, p.requires_prescription, r.customer_id prescription_customer, r.prescribed_at,
          COALESCE(SUM(CASE WHEN m.movement_type='RESERVE' THEN m.quantity ELSE 0 END),0) reserved,
          COALESCE(SUM(CASE WHEN m.movement_type='RELEASE' THEN m.quantity ELSE 0 END),0) released,
          COALESCE(SUM(CASE WHEN m.movement_type='EXIT' THEN m.quantity ELSE 0 END),0) consumed,
          MIN(m.created_at) first_movement, MAX(m.created_at) last_movement,
          MIN(m.unit_cost) smallest_cost, MAX(m.unit_cost) largest_cost,
          MIN(v.product_id) smallest_product, MAX(v.product_id) largest_product,
          MIN(v.branch_id) smallest_branch, MAX(v.branch_id) largest_branch
        FROM content.order_items i JOIN content.orders o ON o.id=i.order_id
        JOIN content.branches b ON b.id=o.branch_id JOIN content.products p ON p.id=i.product_id
        LEFT JOIN content.prescriptions r ON r.id=i.prescription_id
        LEFT JOIN content.inventory_movements m ON m.order_item_id=i.id LEFT JOIN content.inventory v ON v.id=m.inventory_id
        WHERE b.name LIKE %s
        GROUP BY i.id, o.id, p.id, r.id ORDER BY i.id
    """, prefix)


def inventory_history(prefix):
    return rows("""
        SELECT v.id, v.available_quantity, v.reserved_quantity, v.defective_quantity, p.tracks_stock,
          m.movement_type, m.from_reserved, m.quantity, m.unit_cost, m.order_item_id, m.created_at
        FROM content.inventory v JOIN content.branches b ON b.id=v.branch_id
        JOIN content.products p ON p.id=v.product_id LEFT JOIN content.inventory_movements m ON m.inventory_id=v.id
        WHERE b.name LIKE %s ORDER BY v.id, m.created_at, m.id
    """, prefix)


def prescriptions(prefix):
    return rows("""
        SELECT p.*, c.created_at customer_created FROM content.prescriptions p
        JOIN content.branches b ON b.id=p.branch_id JOIN content.customers c ON c.id=p.customer_id
        WHERE b.name LIKE %s ORDER BY p.id
    """, prefix)


def closings(prefix):
    return rows("""
        WITH selected AS (SELECT id FROM content.branches WHERE name LIKE %s), payment_days AS (
          SELECT o.branch_id, (p.created_at AT TIME ZONE 'America/La_Paz')::date AS business_day,
            SUM(CASE WHEN transaction_type='PAYMENT' AND payment_method='CASH' THEN amount ELSE 0 END) cash_income,
            SUM(CASE WHEN transaction_type='REFUND' AND payment_method='CASH' THEN amount ELSE 0 END) cash_refunds,
            SUM(CASE WHEN transaction_type='PAYMENT' AND payment_method='QR' THEN amount ELSE 0 END) qr_income,
            SUM(CASE WHEN transaction_type='REFUND' AND payment_method='QR' THEN amount ELSE 0 END) qr_refunds,
            MAX(p.created_at) last_payment
          FROM content.payments p JOIN content.orders o ON o.id=p.order_id JOIN selected s ON s.id=o.branch_id
          GROUP BY o.branch_id, business_day
        ), expense_days AS (
          SELECT branch_id, (created_at AT TIME ZONE 'America/La_Paz')::date AS business_day, SUM(amount) total, MAX(created_at) last_expense
          FROM content.cash_expenses e JOIN selected s ON s.id=e.branch_id GROUP BY branch_id, business_day
        )
        SELECT c.*, COALESCE(p.cash_income,0) actual_cash_income, COALESCE(p.cash_refunds,0) actual_cash_refunds,
          COALESCE(p.qr_income,0) actual_qr_income, COALESCE(p.qr_refunds,0) actual_qr_refunds,
          COALESCE(e.total,0) actual_cash_expenses, p.last_payment, e.last_expense
        FROM content.cash_closings c JOIN selected s ON s.id=c.branch_id
        LEFT JOIN payment_days p ON p.branch_id=c.branch_id AND p.business_day=c.closing_date
        LEFT JOIN expense_days e ON e.branch_id=c.branch_id AND e.business_day=c.closing_date ORDER BY c.id
    """, prefix)


def duplicate_closings(prefix):
    with connection.cursor() as cursor:
        cursor.execute("""
          SELECT COUNT(*) FROM (SELECT c.branch_id,c.closing_date FROM content.cash_closings c
          JOIN content.branches b ON b.id=c.branch_id WHERE b.name LIKE %s
          GROUP BY c.branch_id,c.closing_date HAVING COUNT(*)>1) repeated
        """, [prefix + "%"])
        return cursor.fetchone()[0]


def expenses(prefix):
    return rows("""
        SELECT e.amount, e.created_at FROM content.cash_expenses e
        JOIN content.branches b ON b.id=e.branch_id WHERE b.name LIKE %s ORDER BY e.id
    """, prefix)


def customers(prefix):
    return rows("SELECT created_at FROM content.customers WHERE full_name LIKE %s ORDER BY id", prefix)
