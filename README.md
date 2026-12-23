---
title: Stock Top Wick
emoji: 🦀
colorFrom: blue
colorTo: pink
sdk: gradio
sdk_version: 5.27.1
app_file: app.py
pinned: false
short_description: 股市k線 top wick 偵測器
---

Check out the configuration reference at https://huggingface.co/docs/hub/spaces-config-reference


---

# Top Wick + Volume 偵測器（含進出場標記）

> [!NOTE]
> **核心平台整合公告**：本專案的「長上影線（Top-Wick）＋ 成交量爆量」因果偵測演算法已正式反哺整合至核心量化平台 **[888 Stock Quant Platform (`stockdata.david888.com`)](https://stockdata.david888.com/)**（API：`GET /api/v1/market/patterns/{ticker}?include_top_wick=true`）。本倉庫保留為獨立 Gradio 單策略回測視覺化工具。

這是一個用於觀察 **K線長上影線（Top Wick）+ 成交量爆量** 的量化策略工具，基於 Python 的 Gradio 介面構建，並結合 yfinance 股票資料進行即時回測與視覺化分析。

## 📌 特色功能

- 偵測具有「上影線長度高於設定比例」且「成交量明顯放大」的 K 線
- 支援 `long`（買進）與 `short`（賣出）兩種策略方向
- 提供：
  - 固定 K 線數出場
  - 追蹤止損邏輯
- 即時圖表標示進出場點（紅叉為進場，綠圓為出場）
- 提供資產變化（Equity Curve）與最大回撤報告

## 🧪 範例策略邏輯

- 偵測長上影線（Top Wick）出現時，搭配爆量作為潛在轉折訊號
- 若選擇「做空」，於出現 Top Wick 時賣出，後續價格下跌則獲利
- 可使用固定天數出場或啟用追蹤止損

## 🔧 如何使用

1. 安裝依賴：
```
   pip install -r requirements.txt
```

2.	執行：

```
python app.py
```

3.	在瀏覽器打開 Gradio UI，自行輸入股票代碼與參數開始回測

📁 檔案結構
	•	app.py：主要程式入口
	•	requirements.txt：依賴套件
	•	README.md：專案說明

⸻

Top Wick + Volume Detector (with Entry/Exit Tags)

This is a technical analysis tool that identifies candlesticks with long upper wicks (Top Wick) and volume spikes, using a visual Gradio interface and real-time stock data from yfinance.

📌 Features
	•	Detects candlesticks with:
	•	Upper wick length above a certain ratio
	•	Volume significantly higher than the moving average
	•	Supports both long (buy) and short (sell) strategies
	•	Entry/exit logic includes:
	•	Fixed-bar exit
	•	Trailing stop-loss
	•	Displays:
	•	Equity curve
	•	Entry (red X) and exit (green circle) points on chart
	•	Performance metrics (e.g. max drawdown)

🧪 Example Strategy Logic
	•	Use Top Wick + volume surge as a potential reversal signal
	•	If short strategy is chosen:
	•	Sell at signal point
	•	Buy back at lower price (profit if price drops)
	•	Configurable exit logic

🔧 How to Use
1.	Install dependencies:

```
pip install -r requirements.txt
```

2.	Run the app:

```
python app.py
```

3.	Open the Gradio UI in browser and start backtesting your stocks

📁 Project Structure
	•	app.py: Main program entry point
	•	requirements.txt: Python dependencies
	•	README.md: This documentation

⸻

Created by tbdavid2019
