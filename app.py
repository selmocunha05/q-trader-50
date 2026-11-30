import streamlit as st
import pandas as pd
import numpy as np

st.set_page_config(page_title="Q-TRADER 50", page_icon="📊", layout="wide")

st.title("Q-TRADER 50")
st.caption("Painel educativo de análise técnica — não constitui recomendação de investimento.")

st.markdown("""
<style>
.stApp {background-color:#101418;color:#e8edf2}
[data-testid="stMetric"] {background:#1b232b;padding:12px;border-radius:10px}
</style>
""", unsafe_allow_html=True)

st.info("Esta versão analisa ficheiros CSV fornecidos pelo utilizador. Não recebe cotações em direto, não liga à XTB e não executa ordens.")

uploaded = st.file_uploader("Carrega um ficheiro CSV com Date, Ticker, Close e opcionalmente Volume", type=["csv"])

@st.cache_data
def indicators(frame):
    out = []
    for ticker, g in frame.groupby("Ticker"):
        g = g.sort_values("Date").copy()
        close = pd.to_numeric(g["Close"], errors="coerce")
        delta = close.diff()
        gain = delta.clip(lower=0).rolling(14).mean()
        loss = (-delta.clip(upper=0)).rolling(14).mean()
        rs = gain / loss.replace(0, np.nan)
        g["RSI14"] = 100 - (100 / (1 + rs))
        g["MM20"] = close.rolling(20).mean()
        g["MM50"] = close.rolling(50).mean()
        ema12 = close.ewm(span=12, adjust=False).mean()
        ema26 = close.ewm(span=26, adjust=False).mean()
        g["MACD"] = ema12 - ema26
        g["MACD_Sinal"] = g["MACD"].ewm(span=9, adjust=False).mean()
        g["Momento20_pct"] = close.pct_change(20) * 100
        if "Volume" in g.columns:
            vol = pd.to_numeric(g["Volume"], errors="coerce")
            g["Volume_Relativo"] = vol / vol.rolling(20).mean()
        else:
            g["Volume_Relativo"] = np.nan
        last = g.iloc[-1]
        score = 0
        score += 20 if pd.notna(last["MM20"]) and close.iloc[-1] > last["MM20"] else 0
        score += 20 if pd.notna(last["MM50"]) and close.iloc[-1] > last["MM50"] else 0
        score += 20 if pd.notna(last["RSI14"]) and 50 <= last["RSI14"] <= 70 else 0
        score += 20 if pd.notna(last["MACD"]) and pd.notna(last["MACD_Sinal"]) and last["MACD"] > last["MACD_Sinal"] else 0
        score += 20 if pd.notna(last["Momento20_pct"]) and last["Momento20_pct"] > 0 else 0
        out.append({
            "Ticker": ticker, "Data": last["Date"].date(),
            "Fecho": close.iloc[-1], "MM20": last["MM20"], "MM50": last["MM50"],
            "RSI14": last["RSI14"], "MACD": last["MACD"],
            "Momento20 (%)": last["Momento20_pct"],
            "Volume relativo": last["Volume_Relativo"], "Pontuação educativa": score
        })
    return pd.DataFrame(out).sort_values("Pontuação educativa", ascending=False)

if uploaded:
    try:
        df = pd.read_csv(uploaded)
        required = {"Date", "Ticker", "Close"}
        if not required.issubset(df.columns):
            st.error("O CSV precisa de conter as colunas Date, Ticker e Close.")
        else:
            df["Date"] = pd.to_datetime(df["Date"], errors="coerce")
            df["Close"] = pd.to_numeric(df["Close"], errors="coerce")
            df = df.dropna(subset=["Date", "Ticker", "Close"])
            counts = df.groupby("Ticker").size()
            valid = counts[counts >= 60].index
            df = df[df["Ticker"].isin(valid)]
            if df.empty:
                st.warning("São necessárias pelo menos 60 sessões por ação para calcular os indicadores.")
            else:
                result = indicators(df)
                st.subheader("Resumo por ação")
                st.dataframe(result, use_container_width=True, hide_index=True)
                st.download_button("Descarregar análise CSV", result.to_csv(index=False).encode("utf-8-sig"),
                                   "q-trader-50-analise.csv", "text/csv")
                st.subheader("Histórico de uma ação")
                selected = st.selectbox("Escolhe o ticker", sorted(df["Ticker"].unique()))
                hist = df[df["Ticker"] == selected].sort_values("Date").set_index("Date")
                st.line_chart(hist["Close"])
                st.caption("A pontuação é uma regra didática simplificada, não uma previsão nem um sinal de compra/venda.")
    except Exception as e:
        st.error(f"Não foi possível ler o ficheiro: {e}")
else:
    st.subheader("Como preparar os dados")
    st.write("O CSV deve ter uma linha por sessão e ação, com estas colunas:")
    st.code("Date,Ticker,Close,Volume\n2026-01-02,AAA,25.40,120000\n2026-01-05,AAA,25.80,135000")
    st.write("Inclui pelo menos 60 sessões por ticker. Usa dados históricos obtidos de uma fonte à tua escolha.")
    st.write("A lista inicial de 50 ações será adicionada numa versão seguinte, depois de validarmos os símbolos.")
