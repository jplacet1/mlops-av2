"""AV2, Parte 2: estatísticas de monitoramento calculadas a partir dos logs JSONL.

Dois relatórios, ambos lidos de arquivos no formato de logs/requisicoes.jsonl:

  latencia  percentis (p25, mediana, p75, p90, p95, p99), IQR, boxplot e violino do
            tempo de resposta do POST /extract (campo latencia_ms)
  drift     distância de Kolmogorov-Smirnov (variáveis contínuas) e Population
            Stability Index (categóricas) entre o conjunto de referência e o de produção

Uso (o manual completo está em monitoring/README.md, seção "Parte 2"):
  uv run python -m monitoring.analise latencia producao/requisicoes.jsonl --sla-ms 15000
  uv run python -m monitoring.analise drift referencia/referencia.jsonl producao/requisicoes.jsonl

Cada comando imprime o relatório em Markdown e grava .md e .png em --saida (padrão docs/parte2).
"""

import argparse
import json
import math
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # sem janela: só grava PNG (o Streamlit desenha a figura por conta própria)
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.ticker import FuncFormatter

from monitoring.api import achatar

PERCENTIS = {"p25": 25, "mediana": 50, "p75": 75, "p90": 90, "p95": 95, "p99": 99}

# Variáveis monitoradas e o teste de cada uma (monitoring/README.md, "Por que estas variáveis").
# Contínuas: reais, reais não negativas e inteiras com faixa maior que 100 (ex.: pixel 0-255).
VARIAVEIS = {
    "entrada_nitidez_512": "KS", "entrada_nitidez": "KS", "entrada_brilho_medio": "KS",
    "entrada_contraste": "KS", "entrada_media_r": "KS", "entrada_media_g": "KS",
    "entrada_media_b": "KS", "entrada_croma_media": "KS", "entrada_frac_escuro": "KS",
    "entrada_frac_claro": "KS", "entrada_amplitude_p5_p95": "KS", "entrada_largura": "KS",
    "entrada_altura": "KS", "entrada_bytes": "KS", "entrada_qualidade_tonal": "PSI",
    "entrada_formato": "PSI", "chamou_modelo": "PSI", "saida_status": "PSI",
    "saida_campos_lidos": "PSI", "saida_confianca_geral": "KS", "saida_consumo": "KS",
}
PRINCIPAIS = ("entrada_nitidez_512", "saida_status")  # as escolhidas na Parte 1


def carregar(caminho: str | Path) -> pd.DataFrame:
    """Uma linha por pedido, com as colunas achatadas como no GET /monitor/variaveis."""
    with open(caminho, encoding="utf-8") as f:
        return pd.DataFrame([achatar(json.loads(linha)) for linha in f if linha.strip()])


# ---------------------------------------------------------------- latência

def grupos_latencia(df: pd.DataFrame) -> dict[str, np.ndarray]:
    """Todos os pedidos e, separados, os que foram ao modelo e os barrados na nitidez:
    as duas populações têm tempos de ordens de grandeza diferentes."""
    df = df[df["http_status"] == 200]
    grupos = {"todos": df["latencia_ms"].to_numpy(float)}
    if "chamou_modelo" in df:
        grupos["foi ao modelo"] = df.loc[df["chamou_modelo"] == True, "latencia_ms"].to_numpy(float)  # noqa: E712
        grupos["barrada na nitidez"] = df.loc[df["chamou_modelo"] == False, "latencia_ms"].to_numpy(float)  # noqa: E712
    return {nome: v for nome, v in grupos.items() if len(v)}


def tabela_latencia(grupos: dict[str, np.ndarray]) -> pd.DataFrame:
    linhas = []
    for nome, v in grupos.items():
        q = dict(zip(PERCENTIS, np.percentile(v, list(PERCENTIS.values()))))
        linhas.append({"grupo": nome, "n": len(v), "mín.": v.min(), **q,
                       "máx.": v.max(), "IQR": q["p75"] - q["p25"], "média": v.mean()})
    return pd.DataFrame(linhas).set_index("grupo").round(1)


def figura_latencia(grupos: dict[str, np.ndarray], sla_ms: float | None = None):
    """Boxplot e violino em escala logarítmica: 10 ms e 10 s precisam caber no mesmo eixo."""
    nomes, dados = list(grupos), list(grupos.values())
    fig, (ax_box, ax_vio) = plt.subplots(1, 2, figsize=(12, 5))

    ax_box.boxplot(dados, whis=1.5)  # bigodes em Q1 - 1,5 IQR e Q3 + 1,5 IQR
    ax_box.set_yscale("log")
    ax_box.yaxis.set_major_formatter(FuncFormatter(lambda y, _: f"{y:.0f}"))
    ax_box.set_title("Boxplot (bigodes a 1,5 IQR)")

    # O violino estima a densidade sobre log10(ms) para os dois modos ficarem visíveis.
    ax_vio.violinplot([np.log10(v) for v in dados], showmedians=True)
    ax_vio.yaxis.set_major_formatter(FuncFormatter(lambda y, _: f"{10 ** y:.0f}"))
    ax_vio.set_title("Violino (densidade em log10 do tempo)")

    for ax in (ax_box, ax_vio):
        ax.set_xticks(range(1, len(nomes) + 1), [f"{n}\n(n={len(d)})" for n, d in zip(nomes, dados)])
        ax.set_ylabel("tempo de resposta (ms)")
        ax.grid(axis="y", alpha=0.3)
    if sla_ms:
        ax_box.axhline(sla_ms, color="red", ls="--", label=f"SLA {sla_ms:g} ms")
        ax_vio.axhline(math.log10(sla_ms), color="red", ls="--", label=f"SLA {sla_ms:g} ms")
        ax_box.legend()
    fig.suptitle("Tempo de resposta do POST /extract")
    fig.tight_layout()
    return fig


def relatorio_latencia(df: pd.DataFrame, sla_ms: float | None) -> str:
    grupos = grupos_latencia(df)
    tab = tabela_latencia(grupos)
    erros = int((df["http_status"] != 200).sum())
    texto = [f"## Tempo de resposta do POST /extract ({len(df)} pedidos, {erros} com erro HTTP)\n",
             "Tempos em ms, medidos no servidor (`latencia_ms`). Percentis com interpolação linear.\n",
             tab.to_markdown(), ""]
    if sla_ms:
        p95 = tab.loc["todos", "p95"]
        veredito = "cumpre" if p95 <= sla_ms else "NÃO cumpre"
        texto.append(f"SLA: p95 ≤ {sla_ms:g} ms. p95 medido: {p95:g} ms, {veredito}.")
    return "\n".join(texto)


# ---------------------------------------------------------------- drift

def ks(ref: np.ndarray, prod: np.ndarray) -> float:
    """Distância KS: maior diferença vertical entre as duas funções de distribuição empíricas."""
    ref, prod = np.sort(ref), np.sort(prod)
    pontos = np.concatenate([ref, prod])
    fda_ref = np.searchsorted(ref, pontos, side="right") / len(ref)
    fda_prod = np.searchsorted(prod, pontos, side="right") / len(prod)
    return float(np.abs(fda_ref - fda_prod).max())


def ks_critico(n: int, m: int, alfa: float = 0.05) -> float:
    """Acima deste valor, as amostras vêm de distribuições diferentes ao nível alfa
    (aproximação assintótica do teste de duas amostras)."""
    return math.sqrt(-math.log(alfa / 2) / 2) * math.sqrt((n + m) / (n * m))


def proporcoes(ref: pd.Series, prod: pd.Series) -> pd.DataFrame:
    categorias = sorted(set(ref) | set(prod), key=str)
    return pd.DataFrame({
        "referência": ref.value_counts(normalize=True).reindex(categorias, fill_value=0),
        "produção": prod.value_counts(normalize=True).reindex(categorias, fill_value=0),
    })


def psi(ref: pd.Series, prod: pd.Series, eps: float = 1e-4) -> float:
    """PSI = soma de (prod - ref) * ln(prod / ref) sobre as categorias.
    Categoria ausente num dos lados recebe eps para o logaritmo não explodir."""
    p = proporcoes(ref, prod).clip(lower=eps)
    return float(((p["produção"] - p["referência"]) * np.log(p["produção"] / p["referência"])).sum())


def leitura_psi(valor: float) -> str:
    # Faixas usuais de mercado (risco de crédito), adotadas também em monitoramento de ML.
    return "estável" if valor < 0.1 else "mudança moderada" if valor < 0.25 else "mudança grande"


def centro(v: pd.Series, teste: str):
    return f"{v.median():.6g}" if teste == "KS" else v.astype(str).mode()[0]


def tabela_drift(ref: pd.DataFrame, prod: pd.DataFrame) -> pd.DataFrame:
    linhas = []
    for var, teste in VARIAVEIS.items():
        if var not in ref or var not in prod:
            continue
        a, b = ref[var].dropna(), prod[var].dropna()
        if teste == "KS":
            valor, limite = ks(a.to_numpy(float), b.to_numpy(float)), ks_critico(len(a), len(b))
            leitura = "difere (α=5%)" if valor > limite else "não difere (α=5%)"
        else:
            valor, limite = psi(a.astype(str), b.astype(str)), 0.25
            leitura = leitura_psi(valor)
        linhas.append({"variável": var, "teste": teste, "n ref.": len(a), "n prod.": len(b),
                       "valor": round(valor, 4), "limite": round(limite, 4), "leitura": leitura,
                       # centro: mediana das contínuas, categoria mais comum das categóricas
                       "centro ref.": centro(a, teste), "centro prod.": centro(b, teste)})
    return pd.DataFrame(linhas).set_index("variável")


def figura_drift(ref: pd.DataFrame, prod: pd.DataFrame, var: str):
    """Contínua: as duas FDAs empíricas e a distância KS marcada. Categórica: barras lado a lado."""
    fig, ax = plt.subplots(figsize=(7, 4))
    a, b = ref[var].dropna(), prod[var].dropna()
    if VARIAVEIS.get(var) == "PSI":
        proporcoes(a.astype(str), b.astype(str)).plot.bar(ax=ax, rot=0)
        ax.set_ylabel("proporção")
        ax.set_title(f"{var}: PSI = {psi(a.astype(str), b.astype(str)):.3f}")
    else:
        a, b = np.sort(a.to_numpy(float)), np.sort(b.to_numpy(float))
        ax.step(a, np.arange(1, len(a) + 1) / len(a), where="post", label="referência")
        ax.step(b, np.arange(1, len(b) + 1) / len(b), where="post", label="produção")
        pontos = np.concatenate([a, b])
        dif = (np.searchsorted(a, pontos, side="right") / len(a)
               - np.searchsorted(b, pontos, side="right") / len(b))
        x = pontos[np.abs(dif).argmax()]
        ya, yb = np.searchsorted(a, x, side="right") / len(a), np.searchsorted(b, x, side="right") / len(b)
        ax.vlines(x, min(ya, yb), max(ya, yb), color="red", lw=2, label=f"KS = {abs(ya - yb):.3f}")
        ax.set_xlabel(var)
        ax.set_ylabel("proporção acumulada")
        ax.set_title(f"{var}: funções de distribuição empíricas")
        ax.legend()
    ax.grid(alpha=0.3)
    fig.tight_layout()
    return fig


def relatorio_drift(ref: pd.DataFrame, prod: pd.DataFrame) -> str:
    tab = tabela_drift(ref, prod)
    linhas = [f"## Drift entre referência ({len(ref)} pedidos) e produção ({len(prod)} pedidos)\n",
              "KS: limite = valor crítico do teste de duas amostras a 5%. "
              "PSI: < 0,1 estável; 0,1 a 0,25 moderado; > 0,25 grande.\n",
              "### Variáveis escolhidas na Parte 1\n", tab.loc[list(PRINCIPAIS)].to_markdown(), "",
              "### Proporções de `saida_status`\n",
              proporcoes(ref["saida_status"].astype(str), prod["saida_status"].astype(str)).round(3).to_markdown(),
              "", "### Todas as variáveis registradas\n", tab.to_markdown()]
    return "\n".join(linhas)


# ---------------------------------------------------------------- linha de comando

def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="comando", required=True)
    lat = sub.add_parser("latencia", help="percentis, boxplot e violino do tempo de resposta")
    lat.add_argument("log", help="arquivo JSONL com os pedidos")
    lat.add_argument("--sla-ms", type=float, help="limite do p95 para conferir o SLA")
    dri = sub.add_parser("drift", help="KS e PSI entre referência e produção")
    dri.add_argument("referencia")
    dri.add_argument("producao")
    for p in (lat, dri):
        p.add_argument("--saida", default="docs/parte2", help="pasta do .md e dos .png")
    args = ap.parse_args()

    saida = Path(args.saida)
    saida.mkdir(parents=True, exist_ok=True)
    if args.comando == "latencia":
        df = carregar(args.log)
        texto = relatorio_latencia(df, args.sla_ms)
        figura_latencia(grupos_latencia(df), args.sla_ms).savefig(saida / "latencia.png", dpi=120)
    else:
        ref, prod = carregar(args.referencia), carregar(args.producao)
        texto = relatorio_drift(ref, prod)
        for var in PRINCIPAIS:
            figura_drift(ref, prod, var).savefig(saida / f"drift_{var}.png", dpi=120)
    (saida / f"{args.comando}.md").write_text(texto + "\n", encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")  # no Windows, pipe ou `> arquivo` usaria cp1252
    print(texto)
    print(f"\nGravado em {saida}/")


if __name__ == "__main__":
    main()
