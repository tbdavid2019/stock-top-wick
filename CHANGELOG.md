# Changelog

## [1.1.0] - 2026-12-23
### Changed
- **核心平台反哺整合**：將「長上影線（Top-Wick）＋ 成交量爆量」因果偵測演算法正式整合至核心量化平台 [`stock-underdog-ml`](https://stockdata.david888.com/)（`GET /api/v1/market/patterns/{ticker}?include_top_wick=true`）。
- 更新 `README.md` 標明與核心平台之對應端點。

## [1.0.1] - 2026-09-10
### Fixed
- 修正回測結束日期區間未包含最後一交易日的問題（`date_ranges.py`, `test_date_ranges.py`）。
