"""Solução exata por enumeração completa, para instâncias pequenas (n <= 9).

Serve como gabarito para validar o modelo PLIM: os dois métodos devem chegar
ao mesmo valor ótimo.

Método:
1. Para cada subconjunto de clientes que cabe em uma viagem (peso <= Q),
   testa todas as ordens de entrega e guarda a melhor que respeita a bateria.
2. Programação dinâmica sobre subconjuntos (representados por máscaras de
   bits) para dividir os n clientes em viagens da melhor forma.
"""

from itertools import permutations
import math

from avaliador import TOL, distancia_viagem, energia_viagem


def _melhor_ordem(inst, clientes, objetivo):
    """Encontra a melhor ordem de visita para um grupo fixo de clientes.

    Testa todas as permutações do grupo, descarta as que excedem a bateria e
    retorna a de menor custo.

    Parâmetros:
        inst: a instância.
        clientes: lista de clientes da viagem.
        objetivo: "distancia" ou "energia".

    Retorna:
        Tupla (custo, ordem) da melhor ordem viável, ou None se nenhuma ordem
        couber na bateria.
    """
    melhor = None
    for ordem in permutations(clientes):
        e = energia_viagem(inst, ordem)
        if e > inst.B + TOL:
            continue
        custo = distancia_viagem(inst, ordem) if objetivo == "distancia" else e
        if melhor is None or custo < melhor[0]:
            melhor = (custo, list(ordem))
    return melhor


def resolver_forca_bruta(inst, objetivo="distancia"):
    """Resolve a instância de forma exata, testando todas as possibilidades.

    Parâmetros:
        inst: a instância (no máximo 9 clientes).
        objetivo: "distancia" ou "energia".

    Retorna:
        Dicionário {"custo": valor ótimo, "viagens": solução ótima}, ou None
        se a instância não tiver solução viável.

    Exceções:
        ValueError: se a instância tiver mais de 9 clientes.
    """
    n = inst.n
    if n > 9:
        raise ValueError("Força bruta só para n <= 9 (fica lenta demais depois disso).")

    # Etapa 1: melhor viagem para cada subconjunto de clientes.
    # O bit i da máscara indica se o cliente i + 1 está no subconjunto.
    viagem = {}   # máscara do subconjunto -> (custo, ordem)
    for mascara in range(1, 1 << n):
        clientes = [i + 1 for i in range(n) if mascara >> i & 1]
        if sum(inst.pesos[c] for c in clientes) > inst.Q + TOL:
            continue
        r = _melhor_ordem(inst, clientes, objetivo)
        if r is not None:
            viagem[mascara] = (r[0] + inst.lambda_troca, r[1])

    # Etapa 2: f[m] = menor custo para atender exatamente os clientes da máscara m.
    total = 1 << n
    f = [math.inf] * total
    escolha = [0] * total
    f[0] = 0.0
    for mascara in range(1, total):
        menor = mascara & -mascara   # a viagem escolhida contém o menor cliente restante
        sub = mascara
        while sub:                   # percorre todos os subconjuntos de "mascara"
            if sub & menor and sub in viagem:
                valor = viagem[sub][0] + f[mascara ^ sub]
                if valor < f[mascara]:
                    f[mascara], escolha[mascara] = valor, sub
            sub = (sub - 1) & mascara

    if math.isinf(f[total - 1]):
        return None

    # Reconstrói a solução a partir das escolhas guardadas.
    viagens, resto = [], total - 1
    while resto:
        sub = escolha[resto]
        viagens.append(viagem[sub][1])
        resto ^= sub
    return {"custo": f[total - 1], "viagens": viagens}
