-- Zippto Night Owl: DuckDB SQL Queries for the 12 Business Questions

-- Q01_delivered_orders_16w
SELECT COUNT(*) AS delivered_orders_all_16w
        FROM orders_delivered;


-- Q02_net_gmv_by_city_since_launch
SELECT
            ROW_NUMBER() OVER (ORDER BY SUM(gmv - refund_gmv) DESC) AS rank,
            city,
            ROUND(SUM(gmv), 2) AS gross_gmv,
            ROUND(SUM(refund_gmv), 2) AS refunded_gmv,
            ROUND(SUM(gmv - refund_gmv), 2) AS net_gmv
        FROM orders_delivered
        WHERE since_launch = TRUE
        GROUP BY city
        ORDER BY net_gmv DESC;


-- Q03_night_order_share_since_launch
SELECT
            COUNT(*) AS total_orders_since_launch,
            SUM(CASE WHEN is_night THEN 1 ELSE 0 END) AS night_orders,
            ROUND(100.0 * SUM(CASE WHEN is_night THEN 1 ELSE 0 END) / COUNT(*), 4) AS night_share_pct
        FROM orders_delivered
        WHERE since_launch = TRUE;


-- Q04_aov_night_vs_day_since_launch
SELECT
            CASE WHEN is_night THEN 'Night (00-04 IST)' ELSE 'Day (04-24 IST)' END AS segment,
            COUNT(*) AS orders,
            ROUND(AVG(gmv), 2) AS avg_order_value_gmv
        FROM orders_delivered
        WHERE since_launch = TRUE
        GROUP BY is_night
        ORDER BY is_night DESC;


-- Q05_on_time_pct_since_launch
SELECT
            CASE WHEN is_night THEN 'Night (00-04 IST)' ELSE 'Day (04-24 IST)' END AS segment,
            COUNT(*) AS orders,
            SUM(CASE WHEN is_on_time THEN 1 ELSE 0 END) AS on_time_orders,
            ROUND(100.0 * AVG(CASE WHEN is_on_time THEN 1.0 ELSE 0.0 END), 2) AS on_time_pct,
            ROUND(AVG(promised_minutes), 2) AS avg_promised_min,
            ROUND(AVG(delivered_minutes), 2) AS avg_delivered_min
        FROM orders_delivered
        WHERE since_launch = TRUE
        GROUP BY is_night
        ORDER BY is_night DESC;


-- Q06_contribution_margin_per_order_since_launch
WITH night_cost AS (
            SELECT SUM(night_store_cost) AS total_night_store_cost
            FROM store_nights
        )
        SELECT
            CASE WHEN o.is_night THEN 'Night (00-04 IST)' ELSE 'Day (04-24 IST)' END AS segment,
            COUNT(*) AS orders,
            ROUND(AVG(o.net_revenue), 2) AS avg_net_revenue,
            ROUND(AVG(o.rider_cost), 2) AS avg_rider_cost,
            ROUND(AVG(o.packaging_cost), 2) AS avg_packaging_cost,
            ROUND(CASE WHEN o.is_night THEN MAX(nc.total_night_store_cost) / COUNT(*) ELSE 0.0 END, 2) AS avg_night_store_cost_incl_zero,
            ROUND((SUM(o.cm_before_store) - CASE WHEN o.is_night THEN MAX(nc.total_night_store_cost) ELSE 0.0 END) / COUNT(*), 2) AS cm_per_order_inr,
            ROUND((SUM(o.cm_before_store_refund_adj) - CASE WHEN o.is_night THEN MAX(nc.total_night_store_cost) ELSE 0.0 END) / COUNT(*), 2) AS cm_per_order_refund_adj_inr
        FROM orders_delivered o
        CROSS JOIN night_cost nc
        WHERE o.since_launch = TRUE
        GROUP BY o.is_night
        ORDER BY o.is_night DESC;


-- Q07_city_night_contribution_margin
WITH city_store_cost AS (
            SELECT city, SUM(night_store_cost) AS total_night_store_cost
            FROM store_nights
            GROUP BY city
        )
        SELECT
            o.city,
            COUNT(*) AS night_orders,
            ROUND(AVG(o.gmv), 2) AS avg_gmv,
            ROUND(AVG(o.net_revenue), 2) AS avg_net_rev,
            ROUND(AVG(o.rider_cost), 2) AS avg_rider_cost,
            ROUND(AVG(o.packaging_cost), 2) AS avg_pkg_cost,
            ROUND(MAX(c.total_night_store_cost) / COUNT(*), 2) AS avg_store_cost_incl_zero,
            ROUND((SUM(o.cm_before_store) - MAX(c.total_night_store_cost)) / COUNT(*), 2) AS cm_per_night_order_inr,
            ROUND(SUM(o.cm_before_store) - MAX(c.total_night_store_cost), 2) AS total_night_cm_inr
        FROM orders_delivered o
        JOIN city_store_cost c ON o.city = c.city
        WHERE o.since_launch = TRUE AND o.is_night = TRUE
        GROUP BY o.city
        ORDER BY cm_per_night_order_inr ASC;


-- Q08_night_repeat_rate_since_launch
WITH cust_night AS (
            SELECT customer_id, COUNT(*) AS night_order_count
            FROM orders_delivered
            WHERE since_launch = TRUE AND is_night = TRUE
            GROUP BY customer_id
        )
        SELECT
            COUNT(*) AS unique_night_customers,
            SUM(CASE WHEN night_order_count >= 2 THEN 1 ELSE 0 END) AS repeat_customers_2plus,
            ROUND(100.0 * SUM(CASE WHEN night_order_count >= 2 THEN 1 ELSE 0 END) / COUNT(*), 2) AS night_repeat_rate_pct
        FROM cust_night;


-- Q09_refund_rate_since_launch
SELECT
            CASE WHEN is_night THEN 'Night (00-04 IST)' ELSE 'Day (04-24 IST)' END AS segment,
            COUNT(*) AS orders,
            ROUND(SUM(gmv), 2) AS gross_gmv,
            ROUND(SUM(refund_gmv), 2) AS refunded_gmv,
            ROUND(100.0 * SUM(refund_gmv) / SUM(gmv), 2) AS refund_rate_gmv_pct,
            ROUND(100.0 * SUM(CASE WHEN is_refunded THEN 1 ELSE 0 END) / COUNT(*), 2) AS refund_rate_orders_pct
        FROM orders_delivered
        WHERE since_launch = TRUE
        GROUP BY is_night
        ORDER BY is_night DESC;


-- Q10_duplicates_removed_sql_check
WITH norm AS (
            SELECT order_id, status, COUNT(*) AS cnt
            FROM orders_raw
            GROUP BY order_id, status
        )
        SELECT
            SUM(cnt - 1) AS total_duplicate_rows_removed_all_status,
            SUM(CASE WHEN status = 'DELIVERED' THEN cnt - 1 ELSE 0 END) AS delivered_dups,
            SUM(CASE WHEN status = 'REFUNDED' THEN cnt - 1 ELSE 0 END) AS refunded_dups,
            SUM(CASE WHEN status = 'CANCELLED' THEN cnt - 1 ELSE 0 END) AS cancelled_dups
        FROM norm
        WHERE cnt > 1;


-- Q11_raw_utc_rows
SELECT
            COUNT(*) AS raw_rows_in_utc,
            ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM orders_raw), 2) AS pct_of_raw_rows
        FROM orders_raw
        WHERE TRIM(created_at) LIKE '%Z';


-- Q12_experiment_night_orders_per_assigned_user
WITH night_by_user AS (
            SELECT customer_id, COUNT(*) AS night_orders
            FROM orders_delivered
            WHERE since_launch = TRUE AND is_night = TRUE
            GROUP BY customer_id
        ),
        joined AS (
            SELECT
                e.customer_id,
                e.experiment_group,
                COALESCE(n.night_orders, 0) AS night_orders
            FROM experiment_assignment e
            LEFT JOIN night_by_user n ON e.customer_id = n.customer_id
        ),
        agg AS (
            SELECT
                experiment_group,
                COUNT(*) AS assigned_users,
                SUM(night_orders) AS total_night_orders,
                SUM(CASE WHEN night_orders > 0 THEN 1 ELSE 0 END) AS active_night_users,
                SUM(night_orders) * 1.0 / COUNT(*) AS night_orders_per_user
            FROM joined
            GROUP BY experiment_group
        )
        SELECT
            experiment_group,
            assigned_users,
            active_night_users,
            total_night_orders,
            ROUND(night_orders_per_user, 6) AS night_orders_per_assigned_user,
            ROUND(100.0 * (night_orders_per_user / (SELECT night_orders_per_user FROM agg WHERE experiment_group = 'control') - 1), 2) AS lift_pct_vs_control
        FROM agg
        ORDER BY experiment_group DESC;

