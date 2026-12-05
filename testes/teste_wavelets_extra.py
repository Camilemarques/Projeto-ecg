"""Testa os braços de wavelet extras, a rodada e a comparação, com um zip FICTÍCIO.

Uso:  python -I testes/teste_wavelets_extra.py
Se o PyWavelets real não estiver instalado, usa um falso (Haar para todas as famílias):
então só a LIGAÇÃO do código é testada. As famílias de verdade só são exercitadas
no Colab (com PyWavelets), pelo teste_wavelet.py.
"""
import pickle, sys, tempfile, zipfile
from pathlib import Path
import numpy as np

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent / "src"))
sys.path.insert(0, str(AQUI))
try:
    import pywt  # noqa: F401
    real = True
except ImportError:
    import _pywt_falso
    sys.modules["pywt"] = _pywt_falso
    real = False

from pipeline import processar_sujeito
from rodada_final import rodar_participantes
from sintetico import gerar_ecg_sintetico, gerar_ppg_sintetico
from wavelets_extra import FAMILIAS_EXTRA, ORDEM, comparar, rodar_wavelets

SUJ = ["S2", "S3", "S4"]


def fabricar(semente, ruido, mov):
    _, e, _ = gerar_ecg_sintetico(duracao=420, semente=semente, rr_medio=0.8, rr_dp=0.12)
    _, p, _ = gerar_ppg_sintetico(duracao=420, semente=semente, rr_medio=0.8, rr_dp=0.12,
                                  atraso=0.3 + 0.4 * semente, ruido=ruido)
    ecg = np.r_[e, e]; bvp = np.r_[p, p]
    rot = np.zeros(len(ecg), dtype=np.int32)
    rot[int(10 * 700):int(370 * 700)] = 1
    rot[int(430 * 700):int(790 * 700)] = 2
    acc = np.random.default_rng(semente).standard_normal((int(840 * 32), 3)) * mov + 60
    return {"signal": {"chest": {"ECG": ecg[:, None]}, "wrist": {"BVP": bvp[:, None], "ACC": acc}},
            "label": rot, "subject": "x"}


with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp)
    zpath = tmp / "WESAD.zip"
    with zipfile.ZipFile(zpath, "w") as z:
        for k, s in enumerate(SUJ):
            pk = tmp / f"{s}.pkl"
            pickle.dump(fabricar(k, 0.1 + 0.1 * k, 2 + 3 * k), open(pk, "wb"))
            z.write(pk, f"WESAD/{s}/{s}.pkl")
            pk.unlink()
    dados = tmp / "dados" / "WESAD"

    # 1) o pipeline: com extras há mais braços, e os 3 braços de sempre NÃO mudam
    pasta = tmp / "dados" / "WESAD"
    rodar_participantes(["S2"], zpath, dados, tmp / "base", apagar_pkl=False)
    df0 = __import__("pandas").read_csv(tmp / "base" / "janelas_S2.csv")
    df1, _ = processar_sujeito(dados, "S2", extras_wavelet=FAMILIAS_EXTRA)
    assert set(df1.braco) == {"sem filtro", "passa-banda", "wavelet"} | {f"wavelet {f}" for f in FAMILIAS_EXTRA}
    a = df0.sort_values(["condicao", "janela", "braco"]).reset_index(drop=True)
    b = df1[df1.braco.isin(df0.braco.unique())].sort_values(["condicao", "janela", "braco"]).reset_index(drop=True)
    assert np.allclose(a.se, b.se, equal_nan=True) and np.allclose(a.pp, b.pp, equal_nan=True)

    # 2) rodada com extras e rodada final nos mesmos participantes; comparação
    rodar_participantes(SUJ, zpath, dados, tmp / "final")
    estado = rodar_wavelets(SUJ, zpath, dados, tmp / "wav")
    assert set(estado.values()) == {"ok"}, estado
    t = comparar(tmp / "wav", pasta_final=tmp / "final", esperados=SUJ)
    assert t["conferencia"].maior_diferenca_se.iloc[0] == 0.0, t["conferencia"]
    assert t["conferencia"].linhas.iloc[0] > 0
    assert "passa-banda - sem filtro" in set(t["diferencas_pareadas_wavelets"].comparacao)   # a figura usa
    assert (tmp / "wav" / "figuras" / "fig_wavelets.png").exists()
    assert (tmp / "wav" / "tabelas" / "diferencas_pareadas_wavelets.csv").exists()
    r = t["resumo_wavelets"]
    assert {b for _, b in r.index} == set(ORDEM), r.index
    assert t["dispersao_entre_familias"].amplitude.notna().all()
print("Testes das wavelets extras: OK" + ("" if real else " (PyWavelets falso: só a ligação foi testada)"))
