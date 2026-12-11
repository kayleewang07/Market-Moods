-- Typed, renamed copy of the raw prices. One row per symbol and trading day.
select
    upper(symbol)               as symbol,
    cast(trade_date as date)    as trade_date,
    cast(open as double)        as open_price,
    cast(high as double)        as high_price,
    cast(low as double)         as low_price,
    cast(close as double)       as close_price,
    cast(volume as double)      as volume,
    source                      as data_source,
    loaded_at
from {{ source('raw', 'daily_prices') }}
