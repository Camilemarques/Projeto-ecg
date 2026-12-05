# Passo 22: tabelas e figura da comparação de famílias de wavelet.
from rodada_final import TODOS
from wavelets_extra import comparar
from IPython.display import Image, display

PASTA_WAV = RAIZ_REPO + '/resultados/wavelets'
t = comparar(PASTA_WAV, pasta_final=RAIZ_REPO + '/resultados/final', esperados=TODOS)
display(Image(PASTA_WAV + '/figuras/fig_wavelets.png'))
