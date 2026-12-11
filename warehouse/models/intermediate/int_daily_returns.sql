-- Day-over-day returns per symbol. A return on day t uses closes from t-1 and t only.
with ordered as (
    select
        symbol,
        trade_date,
        close_price,
        lag(close_price) over (partition by symbol order by trade_date) as prev_close,
        lag(trade_date)  over (partition by symbol order by trade_date) as prev_trade_date
    from {{ ref('stg_daily_prices') }}
)

select
    symbol,
    trade_date,
    close_price,
    prev_close,
    close_price / prev_close - 1                                  as simple_return,
    ln(close_price / prev_close)                                  as log_return,
    {{ dbt.datediff('prev_trade_date', 'trade_date', 'day') }}    as days_since_prev
from ordered
where prev_close is not null
