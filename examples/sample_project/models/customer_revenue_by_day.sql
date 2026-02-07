/* Daily revenue aggregation per customer. */
MODEL (
  name my_schema.customer_revenue_by_day,
  kind INCREMENTAL_BY_TIME_RANGE (
    time_column event_date
  ),
  cron '@daily',
  grain (customer_id, event_date),
  description 'Aggregated daily revenue per customer from orders.',
);

SELECT
  o.customer_id::INT AS customer_id,
  SUM(o.amount)::DOUBLE AS revenue,
  COUNT(*)::INT AS order_count,
  o.event_date::DATE AS event_date
FROM my_schema.orders AS o
WHERE
  o.event_date BETWEEN @start_date AND @end_date
GROUP BY
  o.customer_id,
  o.event_date
