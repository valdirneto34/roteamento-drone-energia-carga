"""Avaliação de soluções: distância, energia e viabilidade.

Uma solução é uma lista de viagens. Cada viagem é a lista de clientes na ordem
de entrega. Exemplo: [[3, 1], [2]] representa duas viagens:
base -> 3 -> 1 -> base e base -> 2 -> base.

Este módulo não resolve o problema: ele calcula o custo de uma solução dada e
confere se ela respeita todas as restrições. É usado pela força bruta, pela
validação do modelo e pelos experimentos.
"""

TOL = 1e-6   # tolerância numérica para comparações com Q e B


def distancia_viagem(inst, rota):
    """Calcula a distância total (m) de uma viagem.

    Soma os trechos base -> primeiro cliente -> ... -> último cliente -> base.

    Parâmetros:
        inst: a instância.
        rota: lista de clientes na ordem de visita.

    Retorna:
        Distância em metros.
    """
    anterior, total = 0, 0.0
    for c in rota:
        total += inst.d[anterior][c]
        anterior = c
    return total + inst.d[anterior][0]


def energia_viagem(inst, rota):
    """Calcula a energia (J) gasta em uma viagem.

    O drone sai da base com todos os pacotes da viagem, e a carga diminui a
    cada entrega. Cada trecho custa k × distância × (m_a + carga a bordo);
    o trecho de volta à base é feito vazio.

    Parâmetros:
        inst: a instância.
        rota: lista de clientes na ordem de visita.

    Retorna:
        Energia em joules.
    """
    carga = sum(inst.pesos[c] for c in rota)
    anterior, total = 0, 0.0
    for c in rota:
        total += inst.k * inst.d[anterior][c] * (inst.m_a + carga)
        carga -= inst.pesos[c]
        anterior = c
    return total + inst.k * inst.d[anterior][0] * inst.m_a   # volta vazio


def avaliar(inst, viagens, objetivo="distancia"):
    """Calcula distância, energia, custo e viabilidade de uma solução completa.

    Confere se todo cliente é atendido exatamente uma vez e se cada viagem
    respeita a carga máxima Q e a bateria B. Não interrompe no primeiro erro:
    reúne todos os problemas encontrados.

    Parâmetros:
        inst: a instância.
        viagens: lista de viagens (cada viagem é uma lista de clientes).
        objetivo: "distancia" ou "energia"; define o valor de "custo".

    Retorna:
        Dicionário com:
            viavel: True se nenhuma restrição foi violada.
            problemas: mensagens descrevendo cada violação.
            n_viagens: número de viagens.
            distancia_m, energia_J: totais da solução.
            custo: objetivo + lambda_troca × número de viagens.
            viagens: para cada viagem, rota, carga, distância, energia e
                percentual da bateria usado.
    """
    problemas = []

    # Todo cliente atendido exatamente uma vez?
    visitados = [c for rota in viagens for c in rota]
    faltando = set(inst.clientes()) - set(visitados)
    repetidos = {c for c in visitados if visitados.count(c) > 1}
    if faltando:
        problemas.append(f"clientes não atendidos: {sorted(faltando)}")
    if repetidos:
        problemas.append(f"clientes atendidos mais de uma vez: {sorted(repetidos)}")

    # Cada viagem respeita a carga máxima e a bateria?
    detalhes = []
    for v, rota in enumerate(viagens, start=1):
        carga = sum(inst.pesos[c] for c in rota)
        dist = distancia_viagem(inst, rota)
        ener = energia_viagem(inst, rota)
        if carga > inst.Q + TOL:
            problemas.append(f"viagem {v}: carga {carga:g} kg > Q = {inst.Q:g} kg")
        if ener > inst.B + TOL:
            problemas.append(f"viagem {v}: energia {ener:.0f} J > B = {inst.B:.0f} J")
        detalhes.append({"rota": list(rota), "carga_kg": carga, "distancia_m": dist,
                         "energia_J": ener, "bateria_usada_%": 100 * ener / inst.B})

    distancia = sum(x["distancia_m"] for x in detalhes)
    energia = sum(x["energia_J"] for x in detalhes)
    base = distancia if objetivo == "distancia" else energia
    return {
        "viavel": not problemas,
        "problemas": problemas,
        "n_viagens": len(viagens),
        "distancia_m": distancia,
        "energia_J": energia,
        "custo": base + inst.lambda_troca * len(viagens),
        "viagens": detalhes,
    }


def orientar_viagens(inst, viagens):
    """Percorre cada viagem no sentido que gasta menos energia.

    Os dois sentidos de uma viagem têm a mesma distância (as distâncias são
    simétricas), mas não a mesma energia, porque a carga diminui a cada
    entrega. Quando o objetivo é distância, o solver escolhe um sentido
    arbitrário; esta função escolhe o mais econômico. A distância não muda, e
    a viagem continua viável, porque a energia só pode diminuir.

    Parâmetros:
        inst: a instância.
        viagens: lista de viagens.

    Retorna:
        Nova lista de viagens, cada uma no sentido de menor energia.
    """
    orientadas = []
    for rota in viagens:
        invertida = list(reversed(rota))
        if energia_viagem(inst, invertida) < energia_viagem(inst, rota) - TOL:
            orientadas.append(invertida)
        else:
            orientadas.append(list(rota))
    return orientadas


def uma_entrega_por_voo(inst):
    """Gera a solução de referência em que cada cliente recebe um voo exclusivo.

    Corresponde ao caso de uma entrega por voo, estudado por Marques e Arroyo
    (SBPO 2025), e serve de base de comparação.

    Parâmetros:
        inst: a instância.

    Retorna:
        Lista de viagens [[1], [2], ..., [n]].
    """
    return [[c] for c in inst.clientes()]
