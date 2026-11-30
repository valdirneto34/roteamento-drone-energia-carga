"""Validação do avaliador e do modelo PLIM.

1. Confere o avaliador com uma conta feita à mão.
2. Compara o PLIM com a força bruta em 32 instâncias pequenas (5 a 8
   clientes, 2 sementes, 2 baterias, 2 objetivos): o valor ótimo deve ser
   igual, e a solução do PLIM deve ser aprovada pelo avaliador.

Uso:
    python testar.py
"""

from avaliador import avaliar
from forca_bruta import resolver_forca_bruta
from instancia import Instancia, gerar_instancia
from parametros import B_4AH, B_8AH, K
from plim import resolver_plim


def teste_avaliador_a_mao():
    """Compara o avaliador com um caso calculado à mão.

    Base em (0, 0); cliente 1 a 1 km com 2 kg; cliente 2 a 2 km com 1 kg,
    ambos no eixo x. Trechos da viagem base -> 1 -> 2 -> base:
    1.000 m com 13,1 kg; 1.000 m com 11,1 kg; 2.000 m com 10,1 kg (vazio).
    """
    inst = Instancia(nome="mao", coords=[(0, 0), (1000, 0), (2000, 0)],
                     pesos=[0, 2, 1], Q=5, B=B_4AH)
    r = avaliar(inst, [[1, 2]])
    esperado = K * (1000 * 13.1 + 1000 * 11.1 + 2000 * 10.1)
    assert abs(r["distancia_m"] - 4000) < 1e-6
    assert abs(r["energia_J"] - esperado) < 1e-6
    assert r["viavel"]
    print(f"Avaliador OK: distância 4000 m, energia {esperado:,.0f} J (conta à mão)")


def comparar(n, semente, B, objetivo):
    """Resolve uma instância pelo PLIM e pela força bruta e compara.

    Parâmetros:
        n: número de clientes.
        semente: semente da instância.
        B: energia da bateria (J).
        objetivo: "distancia" ou "energia".

    Retorna:
        True se os dois métodos chegam ao mesmo valor e a solução do PLIM é
        viável e tem o mesmo custo segundo o avaliador.
    """
    inst = gerar_instancia(n, semente, B=B)
    fb = resolver_forca_bruta(inst, objetivo)
    pl = resolver_plim(inst, objetivo, tempo_limite=120, mostrar_log=False)
    av = avaliar(inst, pl["viagens"], objetivo)
    ok = (abs(fb["custo"] - pl["custo"]) <= 1e-4 * max(1, fb["custo"])
          and av["viavel"] and abs(av["custo"] - pl["custo"]) <= 1e-4 * max(1, pl["custo"]))
    print(f"{inst.nome:28s} {objetivo:9s} força bruta={fb['custo']:12.1f}  "
          f"PLIM={pl['custo']:12.1f}  viagens={len(pl['viagens'])}  "
          f"tempo PLIM={pl['tempo_s']:.2f}s  {'OK' if ok else 'DIFERENTE!'}")
    return ok


if __name__ == "__main__":
    teste_avaliador_a_mao()
    tudo_ok = True
    for n in (5, 6, 7, 8):
        for semente in (1, 2):
            for B in (B_4AH, B_8AH):
                for objetivo in ("distancia", "energia"):
                    tudo_ok &= comparar(n, semente, B, objetivo)
    print("\nTUDO CERTO: PLIM bate com a força bruta." if tudo_ok else "\nATENÇÃO: há diferenças.")
