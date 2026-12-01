"""Dashboard da AV2, Parte 2: latência, KS e PSI na tela, com as mesmas funções de
monitoring/analise.py (os números batem com os relatórios da linha de comando).

Uso: uv run streamlit run monitoring/dashboard.py   (abre http://localhost:8501)
"""

import sys
from pathlib import Path

import streamlit as st

# `streamlit run` põe só monitoring/ no sys.path; sem a raiz, `import monitoring` falha.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from monitoring.analise import (PRINCIPAIS, VARIAVEIS, carregar, figura_drift, figura_latencia,
                                grupos_latencia, proporcoes, tabela_drift, tabela_latencia)

st.set_page_config(page_title="Monitoramento /extract", layout="wide")
st.title("Monitoramento do POST /extract")

with st.sidebar:
    st.header("Conjuntos")
    caminho_ref = st.text_input("Referência (JSONL)", "referencia/referencia.jsonl")
    caminho_prod = st.text_input("Produção (JSONL)", "producao/requisicoes.jsonl")
    sla_ms = st.number_input("SLA: p95 máximo (ms)", min_value=0.0, value=15000.0, step=500.0)

faltando = [c for c in (caminho_ref, caminho_prod) if not Path(c).exists()]
if faltando:
    st.error(f"Arquivo não encontrado: {', '.join(faltando)}. Veja o manual em monitoring/README.md.")
    st.stop()


@st.cache_data
def ler(caminho: str, modificado: float):  # a data de modificação invalida o cache
    return carregar(caminho)


ref = ler(caminho_ref, Path(caminho_ref).stat().st_mtime)
prod = ler(caminho_prod, Path(caminho_prod).stat().st_mtime)

aba_lat, aba_drift = st.tabs(["1. Tempo de resposta", "3. Drift (KS e PSI)"])

with aba_lat:
    conjunto = st.radio("Conjunto", ["produção", "referência"], horizontal=True)
    grupos = grupos_latencia(prod if conjunto == "produção" else ref)
    tab = tabela_latencia(grupos)
    p95 = tab.loc["todos", "p95"]
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("mediana", f"{tab.loc['todos', 'mediana']:,.0f} ms")
    c2.metric("p90", f"{tab.loc['todos', 'p90']:,.0f} ms")
    c3.metric("p95", f"{p95:,.0f} ms", "cumpre o SLA" if p95 <= sla_ms else "fora do SLA",
              delta_color="normal" if p95 <= sla_ms else "inverse")
    c4.metric("p99", f"{tab.loc['todos', 'p99']:,.0f} ms")
    st.dataframe(tab, width="stretch")
    st.pyplot(figura_latencia(grupos, sla_ms or None))

with aba_drift:
    tab = tabela_drift(ref, prod)
    st.subheader("Variáveis escolhidas na Parte 1")
    st.dataframe(tab.loc[list(PRINCIPAIS)], width="stretch")
    col_a, col_b = st.columns(2)
    for col, var in zip((col_a, col_b), PRINCIPAIS):
        col.pyplot(figura_drift(ref, prod, var))
    st.dataframe(proporcoes(ref["saida_status"].astype(str), prod["saida_status"].astype(str)),
                 width="stretch")

    st.subheader("Todas as variáveis registradas")
    st.dataframe(tab, width="stretch")
    var = st.selectbox("Ver distribuição de", [v for v in VARIAVEIS if v in tab.index])
    st.pyplot(figura_drift(ref, prod, var))
