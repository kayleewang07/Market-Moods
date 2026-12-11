-- High must be the day's highest price and Low the lowest (mirrors amrrp.data.validation).
-- A tiny tolerance absorbs floating-point noise from dividend adjustment.
select symbol, trade_date, open_price, high_price, low_price, close_price
from {{ ref('stg_daily_prices') }}
where high_price < greatest(open_price, close_price, low_price) * (1 - 1e-9)
   or low_price  > least(open_price, close_price, high_price) * (1 + 1e-9)
