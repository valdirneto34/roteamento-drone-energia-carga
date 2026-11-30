"""Modelo de Programação Linear Inteira Mista (PLIM) resolvido com o Gurobi.

Problema: 1 drone, 1 base, várias viagens, várias entregas por viagem e
energia dependente da carga a bordo.

Formulação de 2 índices baseada em Cheng, Adulyasak e Rousseau (2020), na
versão linear e com um único drone, usando o modelo de energia de Marques e
Arroyo (SBPO 2025): e_ij = k × d_ij × (m_a + q_ij).

Nós: 0 = saída da base; 1..n = clientes; n+1 = chegada na base (mesmo ponto
físico do nó 0).

Variáveis:
    x[i,j] binária : 1 se o drone voa de i para j.
    q[i,j] >= 0    : carga a bordo no trecho de i para j (kg).
    f[i]   >= 0    : energia gasta na viagem até chegar em i (J);
                     recomeça em 0 a cada saída da base.
"""

import time

import gurobipy as gp
from gurobipy import GRB


def resolver_plim(inst, objetivo="distancia", tempo_limite=600, mostrar_log=True, threads=None):
    """Monta e resolve o PLIM para uma instância.

    Parâmetros:
        inst: a instância.
        objetivo: "distancia" (minimiza a distância total) ou "energia"
            (minimiza a energia total).
        tempo_limite: tempo máximo de solução, em segundos.
        mostrar_log: se True, exibe o registro do Gurobi.
        threads: número de núcleos usados pelo Gurobi (None = automático).

    Retorna:
        Dicionário com:
            status: código de status do Gurobi (2 = ótimo, 9 = tempo limite).
            otimo: True se a otimalidade foi provada.
            tempo_s: tempo de solução (s).
            n_variaveis, n_restricoes: tamanho do modelo.
            custo: valor da melhor solução encontrada (None se não houver).
            limitante: limitante inferior provado pelo Gurobi.
            gap_%: diferença relativa entre custo e limitante, em %.
            viagens: solução no formato de lista de viagens.
    """
    n = inst.n
    N = list(inst.clientes())
    fim = n + 1

    def d(i, j):
        """Distância do arco (i, j), tratando o nó n+1 como a base."""
        return inst.d[0 if i == fim else i][0 if j == fim else j]

    arcos = ([(0, j) for j in N]                          # base -> cliente
             + [(i, j) for i in N for j in N if i != j]    # cliente -> cliente
             + [(i, fim) for i in N])                      # cliente -> base

    m = gp.Model("drone_multiviagem")
    m.Params.OutputFlag = 1 if mostrar_log else 0
    m.Params.TimeLimit = tempo_limite
    if threads:
        m.Params.Threads = threads

    x = m.addVars(arcos, vtype=GRB.BINARY, name="x")
    q = m.addVars(arcos, lb=0.0, ub=inst.Q, name="q")
    f = m.addVars(range(n + 2), lb=0.0, ub=inst.B, name="f")   # f <= B: a bateria nunca acaba
    f[0].UB = 0.0                                               # toda viagem sai com bateria cheia

    # Cada cliente tem exatamente um sucessor e um antecessor.
    m.addConstrs((x.sum(i, "*") == 1 for i in N), name="sai")
    m.addConstrs((x.sum("*", j) == 1 for j in N), name="entra")

    # Fluxo de carga: ao passar por j, a carga cai w_j. Também elimina subciclos.
    m.addConstrs((q.sum("*", j) - q.sum(j, "*") == inst.pesos[j] for j in N), name="carga")

    # Carga só em arcos usados; depois de entregar em i, restam no máximo Q - w_i.
    for (i, j) in arcos:
        cap = inst.Q if i == 0 else inst.Q - inst.pesos[i]
        m.addConstr(q[i, j] <= cap * x[i, j], name=f"cap[{i},{j}]")
    for i in N:
        q[i, fim].UB = 0.0                                      # volta vazio

    # Energia acumulada ao longo da viagem (big-M = B, pois f_i <= B).
    for (i, j) in arcos:
        e_ij = inst.k * d(i, j) * (inst.m_a * x[i, j] + q[i, j])
        m.addConstr(f[j] >= f[i] + e_ij - inst.B * (1 - x[i, j]), name=f"ener[{i},{j}]")

    n_viagens = x.sum(0, "*")
    if objetivo == "distancia":
        base = gp.quicksum(d(i, j) * x[i, j] for (i, j) in arcos)
    elif objetivo == "energia":
        base = gp.quicksum(inst.k * d(i, j) * (inst.m_a * x[i, j] + q[i, j]) for (i, j) in arcos)
    else:
        raise ValueError("objetivo deve ser 'distancia' ou 'energia'")
    m.setObjective(base + inst.lambda_troca * n_viagens, GRB.MINIMIZE)

    inicio = time.perf_counter()
    m.optimize()
    tempo = time.perf_counter() - inicio

    resultado = {
        "status": m.Status,
        "otimo": m.Status == GRB.OPTIMAL,
        "tempo_s": tempo,
        "n_variaveis": m.NumVars,
        "n_restricoes": m.NumConstrs,
        "custo": None, "limitante": None, "gap_%": None, "viagens": None,
    }
    if m.SolCount == 0:
        return resultado

    resultado["custo"] = m.ObjVal
    resultado["limitante"] = m.ObjBound
    resultado["gap_%"] = 100 * m.MIPGap

    # Reconstrói as viagens seguindo os arcos usados a partir de cada saída da base.
    viagens = []
    for j in N:
        if x[0, j].X > 0.5:
            rota, atual = [], j
            while atual != fim:
                rota.append(atual)
                atual = next(k for k in N + [fim] if (atual, k) in x and x[atual, k].X > 0.5)
            viagens.append(rota)
    resultado["viagens"] = viagens
    return resultado
