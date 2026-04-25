import yfinance as yf
import pandas as pd
import numpy as np

def run_backtest(symbol='^NSEI', period='1mo', interval='5m'):
    # Fetch data
    df = yf.download(symbol, period=period, interval=interval)
    if df.empty:
        return None

    # Clean data (handle multi-index if necessary)
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)

    # Calculate EMAs
    df['EMA20'] = df['Close'].ewm(span=20, adjust=False).mean()
    df['EMA50'] = df['Close'].ewm(span=50, adjust=False).mean()
    df['EMA200'] = df['Close'].ewm(span=200, adjust=False).mean()

    # Signal generation
    # 1 if EMA20 > EMA50, else 0
    df['Signal'] = np.where(df['EMA20'] > df['EMA50'], 1, 0)
    df['Position'] = df['Signal'].diff()

    trades = []
    capital = 100000
    shares = 0
    entry_price = 0
    entry_time = None

    for index, row in df.iterrows():
        # Intraday Square-off (at 15:20)
        is_closing_time = index.hour == 15 and index.minute >= 20

        # Buy signal
        if row['Position'] == 1 and not is_closing_time:
            if shares == 0:
                entry_price = float(row['Close'])
                entry_time = index
                shares = capital // entry_price

        # Sell signal or Square-off
        elif (row['Position'] == -1 or is_closing_time) and shares > 0:
            exit_price = float(row['Close'])
            exit_time = index
            pnl = (exit_price - entry_price) * shares
            # Basic cost: 20 per order
            pnl -= 40
            capital += pnl
            trades.append({
                'entry_time': entry_time.strftime('%Y-%m-%d %H:%M'),
                'exit_time': exit_time.strftime('%Y-%m-%d %H:%M'),
                'entry_price': round(entry_price, 2),
                'exit_price': round(exit_price, 2),
                'pnl': round(pnl, 2),
                'tag': 'EMA_CROSS' if row['Position'] == -1 else 'SQ_OFF'
            })
            shares = 0

    # Calculate metrics
    if not trades:
        return {
            'trades': [],
            'metrics': {
                'total_return': 0,
                'sharpe_ratio': 0,
                'win_rate': 0,
                'max_drawdown': 0
            },
            'equity_curve': [],
            'df': df.tail(100).to_dict() # For plotting
        }

    pnl_series = pd.Series([t['pnl'] for t in trades])
    win_rate = (pnl_series > 0).sum() / len(pnl_series) * 100
    total_return = (capital - 100000) / 100000 * 100

    # Sharpe Ratio (Daily-ish)
    daily_returns = pnl_series / 100000
    sharpe = (daily_returns.mean() / daily_returns.std() * np.sqrt(252)) if daily_returns.std() != 0 else 0

    # Max Drawdown
    equity = 100000 + pnl_series.cumsum()
    peak = equity.cummax()
    drawdown = (equity - peak) / peak
    max_drawdown = drawdown.min() * 100

    # Equity curve for chart
    equity_curve = equity.tolist()

    return {
        'trades': trades,
        'metrics': {
            'total_return': round(total_return, 2),
            'sharpe_ratio': round(sharpe, 2),
            'win_rate': round(win_rate, 2),
            'max_drawdown': round(max_drawdown, 2)
        },
        'equity_curve': equity_curve,
        'latest_price': round(float(df['Close'].iloc[-1]), 2),
        'price_change': round(float(df['Close'].iloc[-1] - df['Open'].iloc[0]), 2),
        'chart_data': {
            'times': [i.strftime('%H:%M') for i in df.index[-50:]],
            'closes': df['Close'].tail(50).values.flatten().tolist(),
            'ema20': df['EMA20'].tail(50).values.flatten().tolist(),
            'ema50': df['EMA50'].tail(50).values.flatten().tolist(),
            'ema200': df['EMA200'].tail(50).values.flatten().tolist(),
        }
    }

if __name__ == "__main__":
    results = run_backtest()
    if results:
        print(f"Total Return: {results['metrics']['total_return']}%")
        print(f"Trades: {len(results['trades'])}")
    else:
        print("No data found")
