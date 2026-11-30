"""Parâmetros físicos do drone e da bateria.

Os valores seguem Marques e Arroyo (SBPO 2025), que adotam os parâmetros de
Chauhan et al. (2019). Unidades usadas em todo o projeto: metros (m),
quilogramas (kg) e joules (J).
"""

G = 9.81            # aceleração da gravidade (m/s²)
R_Z = 3.5           # arrasto aerodinâmico (adimensional)
N_E = 0.66          # eficiência energética do conjunto motor-hélice
F_SB = 1.25         # fator de segurança da bateria
M_A = 10.1          # massa do drone vazio (kg)

B_4AH = 319_680.0   # energia da bateria de 4 Ah a 22,2 V (J) = 4 × 22,2 × 3600
B_8AH = 639_360.0   # energia da bateria de 8 Ah a 22,2 V (J) = 8 × 22,2 × 3600

# Energia gasta para transportar 1 kg por 1 metro, em J / (kg·m).
# A energia de um trecho é: K × distância × (M_A + carga a bordo).
K = F_SB * G / (N_E * R_Z)
