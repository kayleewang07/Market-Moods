select symbol, asset_name, asset_class
from {{ ref('assets') }}
