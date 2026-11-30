"""Experimentos computacionais: resolve todas as combinações de cenários e salva em CSV.

Combinações: tamanhos × sementes × cargas máximas × baterias × objetivos
(6 × 3 × 2 × 2 × 2 = 144 execuções na configuração padrão).

Uso:
    python rodar_experimentos.py            # experimento completo
    python rodar_experimentos.py --rapido   # teste rápido (16 execuções, 30 s cada)

A execução pode ser interrompida (Ctrl+C) e retomada: ao rodar de novo, o
script pula as execuções que já estão no CSV.

Arquivos gerados:
    resultados/resultados.csv   uma linha por execução
    resultados/maquina.txt      configuração do computador e do solver
    instancias/*.json           instâncias usadas
"""

import argparse
import csv
import datetime
import os
import platform
import time

import gurobipy as gp

from avaliador import avaliar, orientar_viagens, uma_entrega_por_voo
from instancia import Instancia, gerar_instancia
from parametros import B_4AH, B_8AH, K, M_A
from plim import resolver_plim

# ----------------------------------------------------------------------------
# Configuração do experimento
# ----------------------------------------------------------------------------
TAMANHOS = [8, 10, 12, 15, 20, 25]          # número de clientes
SEMENTES = [1, 2, 3]                        # 3 instâncias por tamanho
CARGAS_Q = [5.0, 10.0]                      # carga máxima por viagem (kg)
BATERIAS = {"4Ah": B_4AH, "8Ah": B_8AH}     # energia da bateria (J)
OBJETIVOS = ["distancia", "energia"]
LADO = 3000.0                               # lado da área quadrada (m), base no centro
TEMPO_LIMITE = 600                          # segundos por execução
THREADS = min(4, os.cpu_count() or 1)       # núcleos usados pelo Gurobi (fixo em todas as execuções)

PASTA = "resultados"
ARQ_CSV = os.path.join(PASTA, "resultados.csv")
ARQ_MAQUINA = os.path.join(PASTA, "maquina.txt")
PASTA_INST = "instancias"

COLUNAS = [
    "instancia", "n", "semente", "Q_kg", "bateria", "B_J", "objetivo",
    "status", "otimo", "custo", "limitante", "gap_%", "tempo_s",
    "n_variaveis", "n_restricoes", "viavel_avaliador",
    "n_viagens", "distancia_m", "energia_J", "energia_bruta_J", "bateria_max_%",
    "dist_1voo_m", "energia_1voo_J", "viagens_1voo",
    "reducao_dist_%", "reducao_energia_%", "viagens",
]

STATUS_TEXTO = {2: "OTIMO", 3: "INVIAVEL", 9: "TEMPO_LIMITE"}


def instancias_do_experimento(tamanhos, sementes):
    """Gera as instâncias do experimento.

    Para cada par (n, semente), sorteia um único conjunto de clientes e cria
    as variações de carga máxima e bateria sobre ele. Assim, as comparações
    entre cenários usam os mesmos clientes e pacotes, e só muda o parâmetro
    estudado. O sorteio usa o cenário mais restritivo (menor Q e menor
    bateria), o que garante que todo cliente é viável sozinho em todas as
    variações.

    Parâmetros:
        tamanhos: lista de números de clientes.
        sementes: lista de sementes.

    Gera:
        Tuplas (n, semente, Q, nome da bateria, instância).
    """
    for n in tamanhos:
        for s in sementes:
            base = gerar_instancia(n, s, lado=LADO, Q=min(CARGAS_Q), B=min(BATERIAS.values()))
            for Q in CARGAS_Q:
                for nome_b, B in BATERIAS.items():
                    inst = Instancia(
                        nome=f"n{n}_s{s}_Q{Q:g}_{nome_b}",
                        coords=base.coords, pesos=base.pesos, Q=Q, B=B,
                    )
                    for c in inst.clientes():   # conferência de segurança
                        assert K * inst.d[0][c] * (2 * M_A + inst.pesos[c]) <= B
                        assert inst.pesos[c] <= Q
                    yield n, s, Q, nome_b, inst


def ja_feitas():
    """Lê o CSV de resultados, se existir, e retorna as execuções já concluídas.

    Retorna:
        Conjunto de pares (nome da instância, objetivo).
    """
    if not os.path.exists(ARQ_CSV):
        return set()
    with open(ARQ_CSV, newline="", encoding="utf-8") as arq:
        return {(linha["instancia"], linha["objetivo"]) for linha in csv.DictReader(arq)}


def salvar_maquina(threads, tempo_limite):
    """Registra a configuração do computador e do solver em resultados/maquina.txt.

    Parâmetros:
        threads: núcleos usados pelo Gurobi.
        tempo_limite: tempo limite por execução (s).
    """
    with open(ARQ_MAQUINA, "w", encoding="utf-8") as arq:
        arq.write(f"Data: {datetime.datetime.now():%d/%m/%Y %H:%M}\n")
        arq.write(f"Sistema: {platform.platform()}\n")
        arq.write(f"Processador: {platform.processor()}\n")
        arq.write(f"Núcleos lógicos: {os.cpu_count()}\n")
        arq.write(f"Python: {platform.python_version()}\n")
        arq.write(f"Gurobi: {'.'.join(map(str, gp.gurobi.version()))}\n")
        arq.write(f"Threads usadas pelo Gurobi: {threads}\n")
        arq.write(f"Tempo limite por execução: {tempo_limite} s\n")


def formatar_viagens(viagens):
    """Converte a lista de viagens em texto para o CSV.

    Exemplo: [[2, 8, 4], [3, 7]] vira "2-8-4|3-7".

    Parâmetros:
        viagens: lista de viagens.

    Retorna:
        Texto com as viagens separadas por "|" e os clientes por "-".
    """
    return "|".join("-".join(map(str, rota)) for rota in viagens) if viagens else ""


def main():
    """Executa o experimento completo (ou o teste rápido, com --rapido)."""
    parser = argparse.ArgumentParser(description="Experimentos do roteamento de drone com energia dependente da carga.")
    parser.add_argument("--rapido", action="store_true", help="teste rápido com poucos casos")
    args = parser.parse_args()

    tamanhos, sementes, tempo_limite = TAMANHOS, SEMENTES, TEMPO_LIMITE
    global ARQ_CSV
    if args.rapido:
        tamanhos, sementes, tempo_limite = [8, 10], [1], 30
        ARQ_CSV = os.path.join(PASTA, "teste_rapido.csv")

    os.makedirs(PASTA, exist_ok=True)
    os.makedirs(PASTA_INST, exist_ok=True)
    salvar_maquina(THREADS, tempo_limite)

    feitas = ja_feitas()
    novo_arquivo = not os.path.exists(ARQ_CSV)
    total = len(tamanhos) * len(sementes) * len(CARGAS_Q) * len(BATERIAS) * len(OBJETIVOS)
    contador, inicio_geral = 0, time.perf_counter()

    with open(ARQ_CSV, "a", newline="", encoding="utf-8") as arq:
        escritor = csv.DictWriter(arq, fieldnames=COLUNAS)
        if novo_arquivo:
            escritor.writeheader()

        for n, s, Q, nome_b, inst in instancias_do_experimento(tamanhos, sementes):
            inst.salvar(os.path.join(PASTA_INST, f"{inst.nome}.json"))
            ref = avaliar(inst, uma_entrega_por_voo(inst))   # referência: 1 entrega por voo

            for objetivo in OBJETIVOS:
                contador += 1
                if (inst.nome, objetivo) in feitas:
                    print(f"[{contador}/{total}] {inst.nome} {objetivo}: já feito, pulando")
                    continue

                r = resolver_plim(inst, objetivo, tempo_limite=tempo_limite,
                                  mostrar_log=False, threads=THREADS)
                linha = {
                    "instancia": inst.nome, "n": n, "semente": s, "Q_kg": Q,
                    "bateria": nome_b, "B_J": inst.B, "objetivo": objetivo,
                    "status": STATUS_TEXTO.get(r["status"], str(r["status"])),
                    "otimo": r["otimo"], "custo": r["custo"], "limitante": r["limitante"],
                    "gap_%": r["gap_%"], "tempo_s": round(r["tempo_s"], 3),
                    "n_variaveis": r["n_variaveis"], "n_restricoes": r["n_restricoes"],
                    "dist_1voo_m": ref["distancia_m"], "energia_1voo_J": ref["energia_J"],
                    "viagens_1voo": ref["n_viagens"],
                }
                if r["viagens"]:
                    energia_bruta = avaliar(inst, r["viagens"], objetivo)["energia_J"]
                    viagens = orientar_viagens(inst, r["viagens"])   # mesmo trajeto, sentido mais econômico
                    av = avaliar(inst, viagens, objetivo)
                    linha.update({
                        "energia_bruta_J": energia_bruta,
                        "viavel_avaliador": av["viavel"],
                        "n_viagens": av["n_viagens"],
                        "distancia_m": av["distancia_m"],
                        "energia_J": av["energia_J"],
                        "bateria_max_%": max(v["bateria_usada_%"] for v in av["viagens"]),
                        "reducao_dist_%": 100 * (1 - av["distancia_m"] / ref["distancia_m"]),
                        "reducao_energia_%": 100 * (1 - av["energia_J"] / ref["energia_J"]),
                        "viagens": formatar_viagens(viagens),
                    })
                escritor.writerow(linha)
                arq.flush()   # grava no disco a cada execução, para retomar se o processo parar

                decorrido = (time.perf_counter() - inicio_geral) / 60
                gap = f"{r['gap_%']:.2f}%" if r["gap_%"] is not None else "sem solução"
                print(f"[{contador}/{total}] {inst.nome:18s} {objetivo:9s} "
                      f"{linha['status']:12s} gap={gap:>8s} tempo={r['tempo_s']:7.1f}s "
                      f"| decorrido: {decorrido:.1f} min")

    print(f"\nPronto. Resultados em {ARQ_CSV}; dados da máquina em {ARQ_MAQUINA}.")


if __name__ == "__main__":
    main()
