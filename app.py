import yfinance as yf
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
import pytz
import ta

# Fetch stock data
def fetch_stock_data(ticker, period, interval):
    try:
        end_date = datetime.now()
        if period in ['1d', '5d', '1wk']:
            start_date = end_date - timedelta(days=7)
        else:
            try:
                days = int(period[:-1]) * 30  # Convert '1mo', '3mo' etc. to days
                start_date = end_date - timedelta(days=days)
            except:
                start_date = end_date - timedelta(days=365 * 5)  # fallback for 'max'
        data = yf.download(ticker, start=start_date, end=end_date, interval=interval)
        if data.empty:
            st.error(f"No data found for {ticker}. Please check the ticker symbol.")
            return None
        return data
    except Exception as e:
        st.error(f"Error fetching data: {e}")
        return None

# Timezone formatting
def process_data(data):
    if data.index.tzinfo is None:
        data.index = data.index.tz_localize('UTC')
    data.index = data.index.tz_convert('US/Eastern')
    data.reset_index(inplace=True)
    data.rename(columns={'Date': 'Datetime'}, inplace=True)
    return data

# Calculate metrics
def calculate_metrics(data):
    last_close = data['Close'].iloc[-1]
    prev_close = data['Close'].iloc[0]
    change = last_close - prev_close
    pct_change = (change / prev_close) * 100
    high = data['High'].max()
    low = data['Low'].min()
    volume = data['Volume'].sum()
    return last_close, change, pct_change, high, low, volume

# Add TA indicators
def add_technical_indicators(data):
    data['SMA_20'] = ta.trend.SMAIndicator(data['Close'], window=20).sma_indicator()
    data['EMA_20'] = ta.trend.EMAIndicator(data['Close'], window=20).ema_indicator()
    data['RSI_14'] = ta.momentum.RSIIndicator(data['Close'], window=14).rsi()
    return data

# App layout
st.set_page_config(layout='wide')
st.title('📈 Real-Time Stock Dashboard')

# Sidebar input
st.sidebar.header('Chart Parameters')
ticker = st.sidebar.text_input('Ticker', 'AAPL')
time_period = st.sidebar.selectbox('Time Period', ['1d', '5d', '1mo', '3mo', '6mo', '1y', '5y', 'max'])
chart_type = st.sidebar.selectbox('Chart Type', ['Candlestick', 'Line'])
indicators = st.sidebar.multiselect('Technical Indicators', ['SMA 20', 'EMA 20', 'RSI 14'])

# Interval map
interval_mapping = {
    '1d': '1m',
    '5d': '5m',
    '1mo': '1h',
    '3mo': '1d',
    '6mo': '1d',
    '1y': '1wk',
    '5y': '1mo',
    'max': '1mo',
}

# Main dashboard
if st.sidebar.button('Update'):
    with st.spinner("Fetching and processing data..."):
        data = fetch_stock_data(ticker, time_period, interval_mapping[time_period])
        if data is not None:
            data = process_data(data)
            data = add_technical_indicators(data)
            last_close, change, pct_change, high, low, volume = calculate_metrics(data)

            # Metrics
            st.metric(label=f"{ticker} Last Price", value=f"{last_close:.2f} USD", delta=f"{change:.2f} ({pct_change:.2f}%)")
            col1, col2, col3 = st.columns(3)
            col1.metric('High', f"{high:.2f} USD")
            col2.metric('Low', f"{low:.2f} USD")
            col3.metric('Volume', f"{volume:,}")

            # Chart
            fig = go.Figure()
            if chart_type == 'Candlestick':
                fig.add_trace(go.Candlestick(x=data['Datetime'], open=data['Open'], high=data['High'],
                                             low=data['Low'], close=data['Close']))
            else:
                fig = px.line(data, x='Datetime', y='Close')

            for indicator in indicators:
                if indicator == 'SMA 20' and not data['SMA_20'].isnull().all():
                    fig.add_trace(go.Scatter(x=data['Datetime'], y=data['SMA_20'], name='SMA 20'))
                elif indicator == 'EMA 20' and not data['EMA_20'].isnull().all():
                    fig.add_trace(go.Scatter(x=data['Datetime'], y=data['EMA_20'], name='EMA 20'))
                elif indicator == 'RSI 14' and not data['RSI_14'].isnull().all():
                    fig.add_trace(go.Scatter(x=data['Datetime'], y=data['RSI_14'], name='RSI 14', yaxis='y2'))

            fig.update_layout(title=f"{ticker.upper()} Stock Chart - {time_period}",
                              xaxis_title='Time',
                              yaxis_title='Price (USD)',
                              yaxis2=dict(title='RSI', overlaying='y', side='right', showgrid=False),
                              height=600)
            st.plotly_chart(fig, use_container_width=True)

            # Historical table
            st.subheader('Historical Data')
            st.dataframe(data[['Datetime', 'Open', 'High', 'Low', 'Close', 'Volume']])

            st.subheader('Technical Indicators')
            st.dataframe(data[['Datetime', 'SMA_20', 'EMA_20', 'RSI_14']])

# Sidebar real-time quotes
st.sidebar.header('Real-Time Stock Prices')
stock_symbols = ['AAPL', 'GOOGL', 'AMZN', 'MSFT']
for symbol in stock_symbols:
    try:
        real_time_data = fetch_stock_data(symbol, '1d', '1m')
        if real_time_data is not None:
            real_time_data = process_data(real_time_data)
            last_price = real_time_data['Close'].iloc[-1]
            open_price = real_time_data['Open'].iloc[0]
            change = last_price - open_price
            pct_change = (change / open_price) * 100
            st.sidebar.metric(f"{symbol}", f"{last_price:.2f} USD", f"{change:.2f} ({pct_change:.2f}%)")
    except Exception as e:
        st.sidebar.warning(f"{symbol} data error: {e}")

# Sidebar about
st.sidebar.subheader('About')
st.sidebar.info("This dashboard shows real-time stock data with technical indicators using Streamlit, Yahoo Finance, and Plotly.")
