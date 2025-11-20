import streamlit as st
import streamlit.components.v1 as components
from tradingview_ta import TA_Handler, Interval
import time
import datetime

# --- 1. 網頁設定 ---
st.set_page_config(page_title="高階戰略指揮中心", layout="wide", page_icon="🛡️")

# CSS 美化
st.markdown("""
<style>
    .metric-card { background-color: #1e1e1e; border-radius: 8px; padding: 10px; }
    .stButton>button { width: 100%; border-radius: 5px; font-weight: bold; border: 1px solid #555; }
    /* 讓文字更清楚 */
    p { font-size: 16px; }
</style>
""", unsafe_allow_html=True)

# --- 2. 側邊欄設定 ---
st.sidebar.title("⚙️ 參數設定")
symbol = st.sidebar.text_input("商品代碼", value="BTCUSDT").upper()
exchange = st.sidebar.text_input("交易所", value="BINANCE").upper()
screener = st.sidebar.selectbox("市場分類", ["crypto", "america"], index=0)
interval_option = st.sidebar.selectbox("時間週期", ["15分鐘", "1小時", "4小時", "1天"], index=1)
st.sidebar.divider()
use_auto_refresh = st.sidebar.checkbox("啟用自動刷新 (每60秒)", value=False)

intervals = {
    "15分鐘": Interval.INTERVAL_15_MINUTES,
    "1小時": Interval.INTERVAL_1_HOUR,
    "4小時": Interval.INTERVAL_4_HOURS,
    "1天": Interval.INTERVAL_1_DAY,
}
my_interval = intervals[interval_option]

# --- 3. 核心函數 ---
def get_data_safe(symbol, exchange, screener, interval):
    try:
        handler = TA_Handler(
            symbol=symbol,
            exchange=exchange,
            screener=screener,
            interval=interval,
            timeout=None
        )
        analysis = handler.get_analysis()
        return analysis, None
    except Exception as e:
        return None, str(e)

# --- 4. 主程式 ---
st.title(f"🦅 {symbol} 全方位戰略分析")

# 手動更新按鈕
if st.button("🔄 獲取最新報價"):
    st.rerun()

# 獲取數據
analysis, error_msg = get_data_safe(symbol, exchange, screener, my_interval)

if error_msg and "429" in error_msg:
    st.error("⚠️ 請求太頻繁，請休息 5 分鐘再試 (429 Error)")
elif analysis:
    # --- A. 基礎數據 ---
    close = analysis.indicators.get("close", 0)
    open_price = analysis.indicators.get("open", 0)
    change = analysis.indicators.get("change", 0)
    rec = analysis.summary.get("RECOMMENDATION", "NEUTRAL")
    
    rec_color = "#00ff7f" if "BUY" in rec else ("#ff4b4b" if "SELL" in rec else "gray")
    
    # 頂部大看板
    col1, col2, col3 = st.columns(3)
    col1.metric("當前價格", f"${close}", f"{round(change, 2)}%")
    col2.markdown(f"<div style='text-align:center'><h3>AI 建議</h3><h2 style='color:{rec_color}'>{rec}</h2></div>", unsafe_allow_html=True)
    
    # 長期趨勢判斷 (替代 MA83)
    sma100 = analysis.indicators.get("SMA100", 0) # 使用 SMA100 作為長線替代
    trend_emoji = "🐂 牛市格局" if close > sma100 else "🐻 熊市格局"
    col3.metric("長線趨勢 (SMA100)", trend_emoji, delta=round(close - sma100, 2))

    st.divider()

    # --- B. 支撐與壓力位預測 (Pivot + Bollinger) ---
    st.subheader("🎯 關鍵點位預測 (Support & Resistance)")
    
    # 1. Pivot Points 計算
    high = analysis.indicators.get("high", close)
    low = analysis.indicators.get("low", close)
    pivot = (high + low + close) / 3
    
    r1 = 2 * pivot - low
    s1 = 2 * pivot - high
    r2 = pivot + (high - low)
    s2 = pivot - (high - low)
    
    # 2. 布林通道 (動態壓力)
    bb_upper = analysis.indicators.get("BB.upper", 0)
    bb_lower = analysis.indicators.get("BB.lower", 0)

    # 顯示表格
    p_col1, p_col2, p_col3, p_col4 = st.columns(4)
    p_col1.error(f"第二壓力 (R2)\n${round(r2, 2)}")
    p_col2.warning(f"第一壓力 (R1)\n${round(r1, 2)}")
    p_col3.success(f"第一支撐 (S1)\n${round(s1, 2)}")
    p_col4.info(f"第二支撐 (S2)\n${round(s2, 2)}")
    
    st.write("") # 空行
    
    # 3. 策略解讀：價格與通道的關係
    strategy_msg = "觀察中..."
    if close > bb_upper:
        strategy_msg = "⚠️ 價格突破布林上緣，短期可能過熱 (超買)"
    elif close < bb_lower:
        strategy_msg = "⚠️ 價格跌破布林下緣，短期可能反彈 (超賣)"
    elif close > r1:
        strategy_msg = "🔥 嘗試突破第一壓力位，多頭強勢"
    elif close < s1:
        strategy_msg = "❄️ 跌破第一支撐位，小心下殺"
    else:
        strategy_msg = "⚖️ 價格位於區間震盪，等待方向"

    st.info(f"💡 **當前策略解讀：** {strategy_msg}")
    st.caption(f"布林通道區間：上緣 ${round(bb_upper, 2)} / 下緣 ${round(bb_lower, 2)}")

    st.divider()

    # --- C. 趨勢與動能詳細數據 ---
    st.subheader("📊 趨勢與動能深度分析")
    
    c1, c2, c3, c4 = st.columns(4)
    
    # EMA 20 (短期趨勢)
    ema20 = analysis.indicators.get("EMA20", 0)
    c1.metric("EMA 20 (短期生命線)", round(ema20, 2), delta=round(close - ema20, 2))
    
    # SMA 100 (長期替代 MA83)
    c2.metric("SMA 100 (長期分界)", round(sma100, 2))
    
    # RSI
    rsi = analysis.indicators.get("RSI", 0)
    rsi_status = "超買" if rsi > 70 else ("超賣" if rsi < 30 else "正常")
    c3.metric("RSI 強弱", f"{round(rsi, 2)} ({rsi_status})")
    
    # MACD
    macd = analysis.indicators.get("MACD.macd", 0)
    macd_signal = analysis.indicators.get("MACD.signal", 0)
    hist = macd - macd_signal
    hist_color = "green" if hist > 0 else "red"
    c4.metric("MACD 動能", round(hist, 2), delta=round(macd, 2))

    st.divider()

    # --- D. TradingView 圖表 (視覺輔助) ---
    chart_symbol = f"{exchange}:{symbol}".replace(".P", "")
    tv_code = f"""
    <div class="tradingview-widget-container">
      <div id="tradingview_chart"></div>
      <script type="text/javascript" src="https://s3.tradingview.com/tv.js"></script>
      <script type="text/javascript">
      new TradingView.widget(
      {{
      "width": "100%", "height": 550,
      "symbol": "{chart_symbol}",
      "interval": "D", "theme": "dark", "locale": "zh_TW",
      "toolbar_bg": "#f1f3f6", "enable_publishing": false, "allow_symbol_change": true,
      "container_id": "tradingview_chart",
      "studies": ["MASimple@tv-basicstudies", "BB@tv-basicstudies"] 
      }}
      );
      </script>
    </div>
    """
    # 注意上面 studies 加入了預設顯示 MA 和 BB
    components.html(tv_code, height=560)

else:
    st.error("❌ 無法獲取數據，請檢查設定。")
    st.code(error_msg)

if use_auto_refresh:
    time.sleep(60)
    st.rerun()