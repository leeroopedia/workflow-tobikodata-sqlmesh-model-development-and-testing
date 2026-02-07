MODEL (
  name my_schema.orders,
  kind INCREMENTAL_BY_TIME_RANGE (
    time_column event_date
  ),
  cron '@daily',
  grain (order_id, event_date),
  description 'Order transactions with customer and amount details.',
);

SELECT
  id::INT AS order_id,
  customer_id::INT AS customer_id,
  amount::DOUBLE AS amount,
  event_date::DATE AS event_date
FROM (
  VALUES
    (1, 1, 120.50, '2024-01-01'),
    (2, 2, 85.00, '2024-01-01'),
    (3, 1, 200.00, '2024-01-02'),
    (4, 3, 45.75, '2024-01-02'),
    (5, 4, 310.00, '2024-01-03'),
    (6, 2, 67.25, '2024-01-03'),
    (7, 5, 150.00, '2024-01-04'),
    (8, 1, 95.50, '2024-01-04'),
    (9, 3, 220.00, '2024-01-05'),
    (10, 4, 180.00, '2024-01-05')
) AS t(id, customer_id, amount, event_date)
WHERE event_date BETWEEN @start_date AND @end_date
