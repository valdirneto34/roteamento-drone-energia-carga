"""Exemplo de uso com 10 clientes.

Gera uma instância, resolve o PLIM com os objetivos distância e energia,
mostra cada viagem e compara com a solução de uma entrega por voo.

Uso:
    python exemplo.py
"""

from avaliador import avaliar, uma_entrega_por_voo
from instancia import gerar_instancia
from parametros import B_4AH
from plim import resolver_plim

inst = gerar_instancia(n=10, semente=1, lado=3000, Q=10, B=B_4AH)
inst.salvar(f"{inst.nome}.json")      # guarda a instância para reprodução

for objetivo in ("distancia", "energia"):
    r = resolver_plim(inst, objetivo, tempo_limite=600, mostrar_log=False)
    av = avaliar(inst, r["viagens"], objetivo)
    print(f"\n=== Objetivo: {objetivo} | ótimo: {r['otimo']} | gap: {r['gap_%']:.2f}% | tempo: {r['tempo_s']:.1f} s")
    print(f"Distância: {av['distancia_m']:.0f} m | Energia: {av['energia_J']:.0f} J | Viagens: {av['n_viagens']}")
    for v, det in enumerate(av["viagens"], start=1):
        print(f"  Viagem {v}: base -> {' -> '.join(map(str, det['rota']))} -> base | "
              f"carga {det['carga_kg']:g} kg | bateria usada {det['bateria_usada_%']:.0f}%")

ref = avaliar(inst, uma_entrega_por_voo(inst))
print(f"\n=== 1 entrega por voo: distância {ref['distancia_m']:.0f} m | energia {ref['energia_J']:.0f} J | "
      f"viagens {ref['n_viagens']}")
