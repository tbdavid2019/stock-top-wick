import pandas as pd
import numpy as np
import gradio as gr
from pybroker import Strategy, YFinance
# 不需要 AlgoRunner，PyBroker 直接使用 Strategy 執行回測
import plotly.graph_objects as go

# 定義偵測Top Wick且附加成交量篩選的Signal函式
def detect_top_wick_with_volume(df: pd.DataFrame, wick_ratio: float = 0.6, volume_multiplier: float = 1.5, min_range: float = 0.001) -> pd.Series:
    body = np.abs(df['close'] - df['open'])
    upper_wick = df['high'] - df[['open', 'close']].max(axis=1)
    lower_wick = df[['open', 'close']].min(axis=1) - df['low']
    total_range = df['high'] - df['low']
    
    # 更嚴謹的處理小範圍 K 線
    significant_range = total_range > min_range
    total_range = total_range.replace(0, 1e-6)
    
    avg_volume = df['volume'].rolling(window=20, min_periods=1).mean()
    
    condition = (
        significant_range &
        (upper_wick / total_range > wick_ratio) &
        (upper_wick > lower_wick) &
        (df['volume'] > avg_volume * volume_multiplier)
    )
    return condition.astype(int)

# 定義交易策略執行函數
def exec_fn(ctx, wick_ratio: float = 0.6, volume_multiplier: float = 1.5, exit_bars: int = 5, use_trailing_stop: bool = False, stop_pct: float = 0.02):
    # 獲取當前 K 線數據
    df = ctx.data
    
    # 計算上影線條件
    condition = detect_top_wick_with_volume(df, wick_ratio=wick_ratio, volume_multiplier=volume_multiplier)
    
    # 如果符合條件，進場做多
    if condition.iloc[-1] == 1:
        ctx.buy_shares = 100  # 假設買入 100 股
    
    # 計算持倉時間
    if hasattr(ctx, 'position_bars') and ctx.position_bars is not None:
        ctx.position_bars += 1
    elif ctx.long_pos():
        ctx.position_bars = 1
    else:
        ctx.position_bars = None
    
    # 出場條件
    if ctx.long_pos() and ctx.position_bars is not None:
        # 固定 bar 出場
        if ctx.position_bars >= exit_bars:
            ctx.sell_all_shares()
            ctx.position_bars = None
        
        # 追蹤止損
        elif use_trailing_stop and df['close'].iloc[-1] < df['close'].iloc[-2] * (1 - stop_pct/100):
            ctx.sell_all_shares()
            ctx.position_bars = None

# 定義回測與結果顯示流程
def run_backtest(symbol: str, start_date: str, end_date: str, wick_ratio: float,
                volume_multiplier: float, exit_bars: int = 5,
                use_trailing_stop: bool = False, stop_pct: float = 0.02,
                timeframe: str = "5m"):
    # 設置數據源
    data_source = YFinance()
    
    # 創建策略
    strategy = Strategy(data_source, start_date=start_date, end_date=end_date)
    
    # 創建執行函數的包裝器，傳入參數
    def exec_fn_wrapper(ctx):
        return exec_fn(ctx, wick_ratio, volume_multiplier, exit_bars, use_trailing_stop, stop_pct)
    
    # 添加執行函數到策略
    strategy.add_execution(exec_fn_wrapper, [symbol])
    
    # 執行回測
    result = strategy.backtest(warmup=20, timeframe=timeframe)
    
    # 獲取權益曲線
    equity_curve = result.equity_curve
    
    # 從結果中提取交易記錄
    trades = result.trades
    
    # 創建信號點和出場點的 DataFrame
    signal_points = pd.DataFrame({
        'timestamp': [trade.entry_time for trade in trades],
        'open': [trade.entry_price for trade in trades],
        'high': [trade.entry_price for trade in trades],  # 假設值
        'low': [trade.entry_price for trade in trades],   # 假設值
        'close': [trade.entry_price for trade in trades],
        'volume': [0 for _ in trades]  # 假設值
    }) if trades else pd.DataFrame()
    
    sell_points = pd.DataFrame({
        'timestamp': [trade.exit_time for trade in trades if trade.exit_time is not None],
        'open': [trade.exit_price for trade in trades if trade.exit_time is not None],
        'high': [trade.exit_price for trade in trades if trade.exit_time is not None],
        'low': [trade.exit_price for trade in trades if trade.exit_time is not None],
        'close': [trade.exit_price for trade in trades if trade.exit_time is not None],
        'volume': [0 for trade in trades if trade.exit_time is not None]
    }) if any(trade.exit_time is not None for trade in trades) else pd.DataFrame()
    
    return equity_curve, signal_points, sell_points

# 畫圖：含 Top Wick 和 Sell 標記的 Plotly 圖
def plot_equity_with_signals(equity_curve: pd.Series, signal_points: pd.DataFrame, sell_points: pd.DataFrame) -> go.Figure:
    fig = go.Figure()

    fig.add_trace(go.Scatter(
        x=equity_curve.index,
        y=equity_curve.values,
        mode='lines',
        name='Equity Curve'
    ))

    if not signal_points.empty:
        # 確保時間戳存在於 equity_curve 中
        valid_signals = signal_points[signal_points['timestamp'].isin(equity_curve.index)]
        if not valid_signals.empty:
            fig.add_trace(go.Scatter(
                x=valid_signals['timestamp'],
                y=[equity_curve.loc[ts] for ts in valid_signals['timestamp']],
                mode='markers',
                marker=dict(color='red', size=8, symbol='x'),
                name='Top Wick Signal'
            ))

    if not sell_points.empty:
        # 確保時間戳存在於 equity_curve 中
        valid_sells = sell_points[sell_points['timestamp'].isin(equity_curve.index)]
        if not valid_sells.empty:
            fig.add_trace(go.Scatter(
                x=valid_sells['timestamp'],
                y=[equity_curve.loc[ts] for ts in valid_sells['timestamp']],
                mode='markers',
                marker=dict(color='green', size=8, symbol='circle'),
                name='Sell Point'
            ))

    fig.update_layout(title='Equity Curve with Signal & Sell Points', xaxis_title='Time', yaxis_title='Equity')
    return fig

# Gradio介面
def gradio_interface(symbol, start_date, end_date, wick_ratio, volume_multiplier, exit_bars=5, use_trailing_stop=False, stop_pct=0.02, timeframe="5m"):
    try:
        # 驗證輸入
        if not symbol or not start_date or not end_date:
            # 創建一個空的圖表而不是返回字符串
            empty_fig = go.Figure()
            empty_fig.add_annotation(
                text="請填寫所有必要欄位",
                xref="paper", yref="paper",
                x=0.5, y=0.5, showarrow=False,
                font=dict(size=20)
            )
            return empty_fig, pd.DataFrame(), "回測失敗"
        
        # 執行回測
        equity_curve, signal_points, sell_points = run_backtest(
            symbol, start_date, end_date, wick_ratio, volume_multiplier,
            exit_bars, use_trailing_stop, stop_pct, timeframe
        )
        
        # 計算回測統計數據
        total_signals = len(signal_points)
        total_trades = len(sell_points)
        if len(equity_curve) > 0:
            final_return = (equity_curve.iloc[-1] / equity_curve.iloc[0] - 1) * 100
            max_drawdown = ((equity_curve / equity_curve.cummax()) - 1).min() * 100
        else:
            final_return = 0
            max_drawdown = 0
        
        stats = f"總信號數: {total_signals}, 總交易數: {total_trades}, 總回報: {final_return:.2f}%, 最大回撤: {max_drawdown:.2f}%"
        
        # 繪製圖表
        fig = plot_equity_with_signals(equity_curve, signal_points, sell_points)
        
        # 準備表格數據 (同時顯示進場和出場點)
        if not signal_points.empty:
            signal_points = signal_points.copy()
            signal_points['類型'] = '進場信號'
        
        if not sell_points.empty:
            sell_points = sell_points.copy()
            sell_points['類型'] = '出場信號'
        
        # 合併表格
        all_points = pd.concat([signal_points, sell_points]).sort_values('timestamp') if not (signal_points.empty and sell_points.empty) else pd.DataFrame()
        table_data = all_points[['timestamp', 'open', 'high', 'low', 'close', 'volume', '類型']] if not all_points.empty else pd.DataFrame()
        
        return fig, table_data, stats
    except Exception as e:
        import traceback
        error_details = traceback.format_exc()
        
        # 創建一個包含錯誤信息的圖表
        error_fig = go.Figure()
        error_fig.add_annotation(
            text=f"發生錯誤: {str(e)}",
            xref="paper", yref="paper",
            x=0.5, y=0.5, showarrow=False,
            font=dict(size=14, color="red")
        )
        
        return error_fig, pd.DataFrame(), f"回測失敗: {str(e)}"

with gr.Blocks() as demo:
    gr.Markdown("""
    # Top Wick + Volume 偵測器 (含進出場標記)
    請輸入參數並開始回測！
    """)
    
    with gr.Tab("基本設定"):
        symbol = gr.Textbox(label="股票代碼 (如: AAPL)", value="AAPL")
        start_date = gr.Textbox(label="開始日期 (yyyy-mm-dd)", value="2024-01-01")
        end_date = gr.Textbox(label="結束日期 (yyyy-mm-dd)", value="2024-04-01")
        timeframe = gr.Dropdown(label="時間框架", choices=["1m", "5m", "15m", "30m", "1h", "1d"], value="5m")
    
    with gr.Tab("進場設定"):
        wick_ratio = gr.Slider(label="上影線比例門檻", minimum=0.1, maximum=1.0, step=0.05, value=0.6)
        volume_multiplier = gr.Slider(label="成交量大於過去平均倍數", minimum=0.5, maximum=5.0, step=0.1, value=1.5)
    
    with gr.Tab("出場設定"):
        exit_bars = gr.Slider(label="固定K線數出場", minimum=1, maximum=20, step=1, value=5)
        use_trailing_stop = gr.Checkbox(label="啟用追蹤止損", value=False)
        stop_pct = gr.Slider(label="止損百分比", minimum=0.5, maximum=10.0, step=0.5, value=2.0, visible=False)
        
        # 當啟用追蹤止損時顯示止損百分比
        use_trailing_stop.change(
            fn=lambda x: gr.update(visible=x),
            inputs=[use_trailing_stop],
            outputs=[stop_pct]
        )
    
    output_plot = gr.Plot()
    output_table = gr.Dataframe()
    output_stats = gr.Textbox(label="回測統計")
    
    btn = gr.Button("開始回測")
    btn.click(
        fn=gradio_interface,
        inputs=[symbol, start_date, end_date, wick_ratio, volume_multiplier, exit_bars, use_trailing_stop, stop_pct, timeframe],
        outputs=[output_plot, output_table, output_stats]
    )

demo.launch()