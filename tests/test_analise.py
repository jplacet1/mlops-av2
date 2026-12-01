"""KS e PSI da Parte 2 (não precisam de Ollama)."""

import numpy as np
import pandas as pd

from monitoring.analise import ks, ks_critico, psi


def test_ks_vale_zero_para_amostras_iguais_e_um_para_disjuntas():
    a = np.arange(100.0)
    assert ks(a, a) == 0
    assert ks(a, a + 1000) == 1


def test_ks_bate_com_a_diferenca_das_fdas_a_mao():
    # FDA de [1,2,3,4] e de [3,4,5,6] diferem no máximo em x=2: 0,5 contra 0
    assert ks(np.array([1.0, 2, 3, 4]), np.array([3.0, 4, 5, 6])) == 0.5


def test_ks_critico_de_100_contra_100_a_5_por_cento():
    assert abs(ks_critico(100, 100) - 0.192) < 0.001


def test_psi_zero_quando_proporcoes_iguais_e_cresce_com_a_mudanca():
    ref = pd.Series(["OK"] * 90 + ["ILEGIVEL"] * 10)
    assert psi(ref, ref) == 0
    leve = psi(ref, pd.Series(["OK"] * 80 + ["ILEGIVEL"] * 20))
    forte = psi(ref, pd.Series(["OK"] * 40 + ["ILEGIVEL"] * 60))
    assert 0 < leve < 0.25 < forte


def test_psi_aceita_categoria_que_so_aparece_num_lado():
    assert np.isfinite(psi(pd.Series(["OK"] * 100), pd.Series(["OK"] * 50 + ["ILEGIVEL"] * 50)))
