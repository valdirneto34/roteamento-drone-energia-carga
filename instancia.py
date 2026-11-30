"""Representação e geração de instâncias do problema.

Uma instância descreve um cenário completo: a base (nó 0), os clientes
(nós 1 a n), o peso do pacote de cada cliente, a carga máxima por viagem (Q)
e a energia da bateria (B).
"""

import json
import math
import random
from dataclasses import asdict, dataclass, field

from parametros import B_4AH, K, M_A


@dataclass
class Instancia:
    """Cenário do problema: base, clientes, pacotes, carga máxima e bateria.

    Atributos:
        nome: identificador da instância.
        coords: coordenadas (x, y) em metros; coords[0] é a base.
        pesos: massa do pacote de cada cliente (kg); pesos[0] = 0 (base).
        Q: carga útil máxima por viagem (kg).
        B: energia da bateria cheia (J).
        m_a: massa do drone vazio (kg).
        k: energia por kg transportado por metro voado, em J / (kg·m).
        lambda_troca: penalidade somada ao objetivo por viagem realizada
            (cada viagem corresponde a uma troca de bateria). Padrão: 0.
        d: matriz de distâncias euclidianas, calculada automaticamente.
    """

    nome: str
    coords: list
    pesos: list
    Q: float
    B: float
    m_a: float = M_A
    k: float = K
    lambda_troca: float = 0.0
    d: list = field(default=None, repr=False)

    def __post_init__(self):
        """Padroniza as coordenadas e calcula a matriz de distâncias.

        As coordenadas são convertidas para tuplas porque, ao ler uma instância
        de um arquivo JSON, elas chegam como listas. A matriz d[i][j] guarda a
        distância em linha reta (m) entre os pontos i e j.
        """
        self.coords = [tuple(c) for c in self.coords]
        if self.d is None:
            self.d = [[math.dist(a, b) for b in self.coords] for a in self.coords]

    @property
    def n(self):
        """Número de clientes (todos os pontos menos a base)."""
        return len(self.coords) - 1

    def clientes(self):
        """Retorna os números dos clientes: 1, 2, ..., n."""
        return range(1, self.n + 1)

    def salvar(self, caminho):
        """Grava a instância em um arquivo JSON (sem a matriz de distâncias).

        Parâmetros:
            caminho: caminho do arquivo a ser criado.
        """
        dados = asdict(self)
        dados.pop("d")
        with open(caminho, "w", encoding="utf-8") as arq:
            json.dump(dados, arq, indent=2, ensure_ascii=False)

    @staticmethod
    def ler(caminho):
        """Lê uma instância gravada por `salvar` e recalcula as distâncias.

        Parâmetros:
            caminho: caminho do arquivo JSON.

        Retorna:
            Um objeto Instancia.
        """
        with open(caminho, encoding="utf-8") as arq:
            return Instancia(**json.load(arq))


def gerar_instancia(n, semente, lado=3000.0, Q=5.0, B=B_4AH,
                    w_min=1.0, w_max=5.0, passo=0.25, lambda_troca=0.0):
    """Gera uma instância aleatória e reproduzível.

    Os clientes são sorteados com distribuição uniforme em um quadrado de lado
    `lado` (m), com a base no centro, na coordenada (0, 0). Os pesos dos
    pacotes são sorteados entre w_min e min(w_max, Q), de `passo` em `passo`,
    como em Marques e Arroyo (SBPO 2025): de 1 a 5 kg, de 0,25 em 0,25 kg.

    Todo cliente gerado é viável sozinho: a ida com o pacote e a volta vazio
    cabem na bateria. Se uma posição sorteada não respeitar isso, outra é
    sorteada, até 10.000 tentativas por cliente.

    Parâmetros:
        n: número de clientes.
        semente: semente do gerador aleatório; a mesma semente gera sempre
            a mesma instância.
        lado: lado da área quadrada de atendimento (m).
        Q: carga útil máxima por viagem (kg).
        B: energia da bateria cheia (J).
        w_min, w_max, passo: faixa e passo dos pesos dos pacotes (kg).
        lambda_troca: penalidade por viagem (ver Instancia).

    Retorna:
        Um objeto Instancia.

    Exceções:
        ValueError: se nenhuma posição viável for encontrada para um cliente,
            o que indica uma área grande demais para a bateria escolhida.
    """
    rng = random.Random(semente)

    # Pesos possíveis: w_min, w_min + passo, ..., até min(w_max, Q).
    # A folga de 1e-9 e o arredondamento evitam perder o último valor por
    # erro de ponto flutuante.
    pesos_possiveis = []
    w = w_min
    while w <= min(w_max, Q) + 1e-9:
        pesos_possiveis.append(round(w, 4))
        w += passo

    coords = [(0.0, 0.0)]   # base no centro da área
    pesos = [0.0]           # a base não recebe pacote
    for _ in range(n):
        peso = rng.choice(pesos_possiveis)
        for _tentativa in range(10_000):
            x = round(rng.uniform(-lado / 2, lado / 2))
            y = round(rng.uniform(-lado / 2, lado / 2))
            dist = math.hypot(x, y)
            # Viagem só com este cliente: ida com drone + pacote, volta com o drone vazio.
            if K * dist * (2 * M_A + peso) <= B:
                break
        else:   # executado só se nenhuma tentativa terminou em break
            raise ValueError("Área grande demais para essa bateria: nenhum ponto viável encontrado.")
        coords.append((x, y))
        pesos.append(peso)

    nome = f"n{n}_s{semente}_L{int(lado)}_Q{Q:g}_B{int(B)}"
    return Instancia(nome=nome, coords=coords, pesos=pesos, Q=Q, B=B, lambda_troca=lambda_troca)
