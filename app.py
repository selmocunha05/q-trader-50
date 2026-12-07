import streamlit as st
import pandas as pd
import numpy as np
import yfinance as yf

st.set_page_config(
    page_title="Q-TRADER 50",
    page_icon="📊",
    layout="wide"
)

st.title("📊 Q-TRADER 50")
st.caption("V2 | Painel educativo de análise quantitativa")

st.info(
    "Dados históricos do Yahoo Finance. Podem ter atraso, "
    "falhas ou indisponibilidade. Esta aplicação é educativa "
    "e não constitui aconselhamento financeiro."
)

# UNIVERSO DE AÇÕES

PT = {
    "EDP.LS": "EDP",
    "BCP.LS": "Banco Comercial Português",
    "GALP.LS": "Galp",
    "JMT.LS": "Jerónimo Martins",
    "SON.LS": "Sonae",
    "NOS.LS": "NOS",
    "RENE.LS": "REN",
    "NVG.LS": "Navigator",
    "SEM.LS": "Semapa",
    "EGL.LS": "Mota-Engil"
}

US = {
    "AAPL": "Apple",
    "MSFT": "Microsoft",
    "NVDA": "NVIDIA",
    "AMZN": "Amazon",
    "GOOGL": "Alphabet",
    "META": "Meta",
    "BRK-B": "Berkshire Hathaway",
    "JPM": "JPMorgan Chase",
    "V": "Visa",
    "MA": "Mastercard",
    "WMT": "Walmart",
    "COST": "Costco",
    "HD": "Home Depot",
    "PG": "Procter & Gamble",
    "KO": "Coca-Cola",
    "PEP": "PepsiCo",
    "JNJ": "Johnson & Johnson",
    "LLY": "Eli Lilly",
    "ABBV": "AbbVie",
    "MRK": "Merck",
    "XOM": "Exxon Mobil",
    "CVX": "Chevron",
    "CAT": "Caterpillar",
    "GE": "GE Aerospace",
    "HON": "Honeywell",
    "IBM": "IBM",
    "ORCL": "Oracle",
    "CRM": "Salesforce",
    "NFLX": "Netflix",
    "ADBE": "Adobe",
    "AMD": "AMD",
    "QCOM": "Qualcomm",
    "CSCO": "Cisco",
    "DIS": "Walt Disney",
    "MCD": "McDonald's",
    "NKE": "Nike",
    "BAC": "Bank of America",
    "GS": "Goldman Sachs",
    "UNH": "UnitedHealth",
    "TMO": "Thermo Fisher"
}

UNIVERSE = {**PT, **US}


# RECOLHA DE DADOS

@st.cache_data(ttl=21600, show_spinner=False)
def fetch_data():

    found = {}

    raw = yf.download(
        list(UNIVERSE.keys()),
        period="6mo",
        interval="1d",
        auto_adjust=True,
        group_by="ticker",
        threads=True,
        progress=False,
        timeout=30
    )

    if raw is None or raw.empty:
        return found

    for symbol in UNIVERSE:

        try:
            if isinstance(raw.columns, pd.MultiIndex):

                if symbol in raw.columns.get_level_values(0):
                    frame = raw[symbol].copy()

                elif symbol in raw.columns.get_level_values(1):
                    frame = raw.xs(
                        symbol,
                        axis=1,
                        level=1
                    ).copy()

                else:
                    continue

            else:
                frame = raw.copy()

            if "Close" not in frame.columns:
                continue

            frame["Close"] = pd.to_numeric(
                frame["Close"],
                errors="coerce"
            )

            frame = frame.dropna(subset=["Close"])

            if len(frame) >= 55:
                found[symbol] = frame

        except Exception:
            continue

    return found


# INDICADORES TÉCNICOS

def metrics(frame):

    close = pd.to_numeric(
        frame["Close"],
        errors="coerce"
    ).dropna()

    if len(close) < 55:
        return None

    delta = close.diff()

    gain = delta.clip(lower=0).rolling(14).mean()
    loss = (-delta.clip(upper=0)).rolling(14).mean()

    rs = gain / loss.replace(0, np.nan)

    rsi = 100 - (100 / (1 + rs))

    rsi = rsi.mask(
        (loss == 0) & (gain > 0),
        100
    )

    rsi = rsi.mask(
        (loss == 0) & (gain == 0),
        50
    )

    mm20 = close.rolling(20).mean()
    mm50 = close.rolling(50).mean()

    ema12 = close.ewm(
        span=12,
        adjust=False
    ).mean()

    ema26 = close.ewm(
        span=26,
        adjust=False
    ).mean()

    macd = ema12 - ema26

    signal = macd.ewm(
        span=9,
        adjust=False
    ).mean()

    momentum = close.pct_change(20) * 100

    i = -1

    score = 0

    score += 20 if close.iloc[i] > mm20.iloc[i] else 0
    score += 20 if close.iloc[i] > mm50.iloc[i] else 0

    score += (
        20 if pd.notna(rsi.iloc[i])
        and 50 <= rsi.iloc[i] <= 70
        else 0
    )

    score += 20 if macd.iloc[i] > signal.iloc[i] else 0

    score += 20 if momentum.iloc[i] > 0 else 0

    return {
        "Data": pd.Timestamp(close.index[-1]).date(),
        "Fecho": round(float(close.iloc[i]), 4),
        "MM20": round(float(mm20.iloc[i]), 4),
        "MM50": round(float(mm50.iloc[i]), 4),
        "RSI (14)": round(float(rsi.iloc[i]), 2),
        "MACD": round(float(macd.iloc[i]), 4),
        "Momentum 20d (%)": round(float(momentum.iloc[i]), 2),
                    "Q-TRADER SCORE": score
    }


# ATUALIZAÇÃO

if st.button("🔄 Atualizar dados agora"):
    fetch_data.clear()

with st.spinner("A consultar dados históricos..."):
    try:
        market = fetch_data()
    except Exception as error:
        st.error(f"Erro na consulta dos dados: {error}")
        st.stop()

if not market:
    st.error(
        "Não foi possível obter dados neste momento. "
        "Tenta novamente mais tarde."
    )
    st.stop()


# CONSTRUÇÃO DA TABELA

rows = []

for symbol, frame in market.items():

    result = metrics(frame)

    if result is not None:

        rows.append({
            "Mercado": (
                "Portugal" if symbol.endswith(".LS")
                else "Estados Unidos"
            ),
            "Símbolo": symbol,
            "Empresa": UNIVERSE[symbol],
            **result
        })

if not rows:
    st.warning("Não existem dados suficientes para calcular os indicadores.")
    st.stop()

table = pd.DataFrame(rows)


# INDICADORES GERAIS

st.subheader("Visão geral do mercado")

a, b, c = st.columns(3)

a.metric(
    "Ações com dados",
    f"{len(table)}/50"
)

pt_count = len(
    table[table["Mercado"] == "Portugal"]
)

us_count = len(
    table[table["Mercado"] == "Estados Unidos"]
)

b.metric("Portugal", f"{pt_count}/10")
c.metric("Estados Unidos", f"{us_count}/40")

latest = pd.to_datetime(table["Data"]).max()

st.caption(
    f"Data mais recente disponível: {latest.date()} | "
    "Cache de atualização: até 6 horas."
)


# TABELAS POR MERCADO

st.subheader("Análise das ações")

tabs = st.tabs([
    "Todas as ações",
    "Portugal",
    "Estados Unidos"
])

for tab, name in zip(
    tabs,
    [None, "Portugal", "Estados Unidos"]
):

    with tab:

        if name is None:
            view = table.copy()
        else:
            view = table[
                table["Mercado"] == name
            ].copy()

        view = view.sort_values(
            ["Q-TRADER SCORE", "Símbolo"],
            ascending=[False, True]
        )
        def cor_classificacao(valor):
         if valor == "Elevada":
             return "background-color: #166534; color: white"
         elif valor == "Intermédia positiva":
             return "background-color: #86efac; color: black"
         elif valor == "Intermédia":
             return "background-color: #facc15; color: black"
         else:
             return "background-color: #dc2626; color: white"
        view["Classificação"] = view["Q-TRADER SCORE"].apply(
    lambda s: "Elevada" if s >= 80 else
    "Intermédia positiva" if s >= 60 else
    "Intermédia" if s >= 40 else
    "Baixa"
        )
        view_estilizada = view.style.applymap(
    cor_classificacao,
    subset=["Classificação"]
        )
        st.dataframe(
            view_estilizada,
            use_container_width=True,
            hide_index=True
        )

        st.download_button(
            "📥 Descarregar CSV",
            data=view.to_csv(
                index=False
            ).encode("utf-8-sig"),
            file_name=f"q-trader-50-{name or 'todas'}.csv",
            mime="text/csv",
            key=f"csv-{name}"
        )


# HISTÓRICO

st.subheader("Histórico das cotações")

symbol = st.selectbox(
    "Escolhe uma ação",
    sorted(market.keys()),
    format_func=lambda s: f"{s} — {UNIVERSE[s]}"
)

history = market[symbol]["Close"].dropna()

st.line_chart(
    history,
    use_container_width=True
)

# ANÁLISE TÉCNICA
st.subheader("📊 Análise técnica")

mm20 = history.rolling(20).mean()
mm50 = history.rolling(50).mean()

indicadores = pd.DataFrame({
    "Fecho": history,
    "MM20": mm20,
    "MM50": mm50
}).dropna()

st.write("Evolução da cotação e médias móveis")
st.line_chart(indicadores, use_container_width=True)

# RSI
variacao = history.diff()
ganhos = variacao.clip(lower=0)
perdas = -variacao.clip(upper=0)

media_ganhos = ganhos.ewm(
    alpha=1/14, min_periods=14, adjust=False
).mean()

media_perdas = perdas.ewm(
    alpha=1/14, min_periods=14, adjust=False
).mean()

rs = media_ganhos / media_perdas.replace(0, np.nan)
rsi = 100 - (100 / (1 + rs))
rsi = rsi.mask(media_perdas.eq(0), 100)

st.write("Indicador RSI (14 dias)")
st.line_chart(rsi.dropna(), use_container_width=True)

# INTERPRETAÇÃO
if len(indicadores) > 0 and not pd.isna(rsi.iloc[-1]):
    ultimo_fecho = history.iloc[-1]
    ultima_mm20 = mm20.iloc[-1]
    ultima_mm50 = mm50.iloc[-1]
    ultimo_rsi = rsi.iloc[-1]

    st.metric("RSI", f"{ultimo_rsi:.2f}")

    if ultimo_fecho > ultima_mm20 > ultima_mm50:
        st.success("Tendência positiva")
    elif ultimo_fecho < ultima_mm20 < ultima_mm50:
        st.error("Tendência negativa")
    else:
        st.info("Tendência sem confirmação")

    if ultimo_rsi > 70:
        st.warning("RSI elevado: zona habitualmente considerada sobrecomprada")
    elif ultimo_rsi < 30:
        st.warning("RSI baixo: zona habitualmente considerada sobrevendida")
    else:
        st.info("RSI em zona intermédia")
else:
    st.info("Dados históricos insuficientes para calcular os indicadores.")

# NOTAS

with st.expander("Notas e limitações"):

    st.write("""
    - A lista contém 50 símbolos selecionados inicialmente.
    - A disponibilidade dos símbolos portugueses deve ser validada.
    - Os dados são históricos e diários.
    - A atualização automática depende do Yahoo Finance.
    - O cache tem duração de até 6 horas.
    - A pontuação é uma regra educativa simples.
    - Não representa uma previsão nem um sinal de compra ou venda.
    - A aplicação não liga à XTB nem executa ordens.
    """)
