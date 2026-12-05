"""Comparação de famílias de wavelet (pedido do professor, 16/11/2026).

SÓ a família muda; nível 6, limiar universal suave só em D1-D3 (> 4 Hz), A6 zerada,
detector e alinhamento são os mesmos da rodada final. As famílias foram fixadas
ANTES de rodar (ver docs/decisoes_metodo.md).
"""

from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from analise import carregar_resultados, diferencas_pareadas, erro_rmssd, por_participante  # noqa: E402
from rodada_final import rodar_participantes  # noqa: E402

FAMILIAS_EXTRA = ("sym4", "coif3", "bior3.5", "haar")
BRACOS_BASE = ("sem filtro", "passa-banda")
ORDEM = BRACOS_BASE + ("wavelet db4",) + tuple(f"wavelet {f}" for f in FAMILIAS_EXTRA)
METRICAS = ("se", "pp", "ganho_sobre_acaso", "se50")


def rodar_wavelets(sujeitos, zip_wesad, pasta_dados, pasta_resultados, **kw):
    """Roda os participantes com os 3 braços da rodada final + as famílias extras."""
    return rodar_participantes(sujeitos, zip_wesad, pasta_dados, pasta_resultados,
                               extras_wavelet=FAMILIAS_EXTRA, **kw)


def _renomear(df):
    return df.assign(braco=df.braco.replace({"wavelet": "wavelet db4"}))


def verificar_reproducao(df, pasta_final, tol=1e-9):
    """
    Confere que os braços sem filtro, passa-banda e wavelet db4 desta rodada dão
    EXATAMENTE os mesmos valores da rodada final (mesmo código e mesmos dados).
    Devolve (n_comparadas, maior_diferenca). Sem a pasta final, devolve None.
    """
    pasta_final = Path(pasta_final) if pasta_final else None
    if pasta_final is None or not any(pasta_final.glob("janelas_*.csv")):
        return None
    ref = _renomear(carregar_resultados(pasta_final)[0])
    chave = ["sujeito", "condicao", "janela", "braco"]
    m = df[df.braco.isin(ORDEM[:3])].merge(ref, on=chave, suffixes=("", "_final"))
    if m.empty:
        return 0, float("nan")
    dif = float(np.nanmax(np.abs(m["se"] - m["se_final"])))
    return len(m), dif


def comparar(pasta_resultados, pasta_final=None, esperados=None):
    """
    Nome: comparar
    Objetivo: comparar as famílias de wavelet entre si, com o passa-banda e o sem filtro.
    Entradas: pasta_resultados (CSV da rodada com famílias extras); pasta_final (CSV
              da rodada final, para a conferência de reprodução); esperados (lista).
    Saídas: dict de tabelas; grava tabelas/*.csv e figuras/fig_wavelets.png na pasta.
    Pré-condições: CSV gerados por rodar_wavelets.
    Pós-condições: nenhuma janela é descartada; p de Wilcoxon e IC são descritivos.
    Autoras: <nomes>
    """
    pasta = Path(pasta_resultados)
    df, faltando = carregar_resultados(pasta, esperados)
    df = _renomear(df)
    bracos = [b for b in ORDEM if b in set(df.braco)]
    part = por_participante(df)
    part = part[part.braco.isin(bracos)]
    resumo = (part.groupby(["condicao", "braco"])[["se", "pp", "se50", "ganho_sobre_acaso"]]
              .agg(["mean", "std"]).round(3))
    resumo = resumo.reindex([(c, b) for c in ("baseline", "estresse") for b in bracos])
    wav = [b for b in bracos if b.startswith("wavelet")]
    comps = [("passa-banda", "sem filtro")] + [(w, "sem filtro") for w in wav]
    comps += [(w, "passa-banda") for w in wav]
    comps += [(w, "wavelet db4") for w in wav if w != "wavelet db4"]
    dif = diferencas_pareadas(part, comps, metricas=METRICAS)
    medias = part[part.braco.isin(wav)].groupby(["condicao", "braco"]).se.mean().unstack()
    disp = pd.DataFrame({"menor": medias.min(axis=1), "maior": medias.max(axis=1)})
    disp["amplitude"] = disp.maior - disp.menor
    rm_todas, _ = erro_rmssd(df)
    t = {"resumo_wavelets": resumo, "diferencas_pareadas_wavelets": dif,
         "dispersao_entre_familias": disp.round(4), "rmssd_erro_wavelets": rm_todas}
    (pasta / "tabelas").mkdir(exist_ok=True)
    for nome, tab in t.items():
        tab.to_csv(pasta / "tabelas" / f"{nome}.csv")
    _figura(dif, wav, pasta / "figuras")

    rep = verificar_reproducao(df, pasta_final)
    print(f"{df.sujeito.nunique()} participantes, {len(df) // max(1, len(bracos))} janelas.")
    if faltando:
        print(f"ATENÇÃO: faltam {faltando}")
    if rep is None:
        print("Conferência com a rodada final: não feita (informe pasta_final).")
    else:
        print(f"Conferência com a rodada final: {rep[0]} linhas comparadas, maior diferença "
              f"de Se = {rep[1]:.2e} (esperado: 0).")
    print("\nResumo entre participantes (média e desvio padrão):\n", resumo.to_string())
    print("\nSe média por família de wavelet: menor, maior e amplitude:\n", t["dispersao_entre_familias"].to_string())
    print("\nDiferenças pareadas (Se, +P, ganho, Se a 50 ms; IC95% por bootstrap):\n",
          dif.to_string(index=False))
    print("\nErro de RMSSD (ms), todas as janelas:\n", rm_todas.to_string())
    t["conferencia"] = pd.DataFrame([{"linhas": None if rep is None else rep[0],
                                      "maior_diferenca_se": None if rep is None else rep[1]}])
    return t


def _figura(dif, wav, pasta_fig):
    """Diferença de Se em relação ao sem filtro, por braço, com IC95%, em cada condição."""
    Path(pasta_fig).mkdir(parents=True, exist_ok=True)
    fig, axs = plt.subplots(1, 2, figsize=(10, 3.6), sharey=True)
    nomes = ["passa-banda"] + list(wav)
    for ax, cond in zip(axs, ("baseline", "estresse")):
        for i, b in enumerate(nomes):
            comp = f"{b} - sem filtro"
            d = dif[(dif.condicao == cond) & (dif.metrica == "se") & (dif.comparacao == comp)]
            if d.empty:
                continue
            m, lo, hi = float(d.media.iloc[0]), float(d.ic95_inf.iloc[0]), float(d.ic95_sup.iloc[0])
            ax.errorbar(m, i, xerr=[[m - lo], [hi - m]], fmt="o", color="tab:red" if b == "passa-banda" else "tab:blue",
                        capsize=3)
        ax.axvline(0, color="k", lw=0.8)
        ax.set_yticks(range(len(nomes)))
        ax.set_yticklabels(nomes)
        ax.invert_yaxis()
        ax.set_title(cond)
        ax.set_xlabel("diferença de Se em relação ao sem filtro\n(média entre participantes e IC95%)")
    plt.tight_layout()
    plt.savefig(Path(pasta_fig) / "fig_wavelets.png", dpi=200)
    plt.close(fig)
