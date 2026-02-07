MODEL (
  name my_schema.customers,
  kind FULL,
  cron '@daily',
  grain customer_id,
  description 'Customer dimension table with basic attributes.',
);

SELECT
  id::INT AS customer_id,
  name::TEXT AS customer_name,
  segment::TEXT AS segment
FROM (
  VALUES
    (1, 'Alice', 'enterprise'),
    (2, 'Bob', 'mid_market'),
    (3, 'Charlie', 'smb'),
    (4, 'Diana', 'enterprise'),
    (5, 'Eve', 'mid_market')
) AS t(id, name, segment)
