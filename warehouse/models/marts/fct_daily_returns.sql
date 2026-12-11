-- Daily returns with trailing risk measures. Every window looks backward only, so a
-- row for day t never uses information after t (the same rule the research code follows).
with prices as (
    select
        symbol,
        trade_date,
        close_price,
        max(close_price) over (
            partition by symbol order by trade_date
            rows between unbounded preceding and current row
        ) as running_peak
    from {{ ref('stg_daily_prices') }}
),

windowed as (
    select
        r.symbol,
        r.trade_date,
        r.close_price,
        r.simple_return,
        r.log_return,
        p.close_price / p.running_peak - 1 as drawdown,
        stddev_samp(r.log_return) over (
            partition by r.symbol order by r.trade_date
            rows between 20 preceding and current row
        ) as rolling_std_21d,
        count(*) over (
            partition by r.symbol order by r.trade_date
            rows between 20 preceding and current row
        ) as rolling_obs_21d
    from {{ ref('int_daily_returns') }} as r
    inner join prices as p
        on p.symbol = r.symbol and p.trade_date = r.trade_date
)

select
    w.symbol,
    a.asset_class,
    w.trade_date,
    w.close_price,
    w.simple_return,
    w.log_return,
    w.drawdown,
    case when w.rolling_obs_21d = 21 then w.rolling_std_21d * sqrt(252) end as volatility_21d_annualized
from windowed as w
left join {{ ref('dim_assets') }} as a
    on a.symbol = w.symbol
