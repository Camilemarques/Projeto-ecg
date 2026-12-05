# Passo 21: comparar famílias de wavelet (pedido do professor).
# Roda os 15 participantes de novo com sym4, coif3, bior3.5 e haar, além dos 3 braços de
# sempre. Cerca de 40 a 50 min, com checkpoint no Drive (pode retomar se desconectar).
from rodada_final import TODOS
from wavelets_extra import rodar_wavelets

PASTA_WAV = RAIZ_REPO + '/resultados/wavelets'
estado = rodar_wavelets(TODOS, ZIP_WESAD, PASTA_DADOS, PASTA_WAV)
