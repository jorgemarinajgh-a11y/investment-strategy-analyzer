"""Compact historical price summaries."""
def display_stock_info(ticker_symbol, data):
    close = data["Close"]
    print(f"{ticker_symbol}: first={close.iloc[0]:.2f}, last={close.iloc[-1]:.2f}, "
          f"min={close.min():.2f}, max={close.max():.2f}")
