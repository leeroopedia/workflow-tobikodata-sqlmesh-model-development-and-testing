AUDIT (
  name assert_positive_revenue,
  description 'Ensures that customer revenue values are non-negative.'
);
SELECT *
FROM @this_model
WHERE revenue < 0;
