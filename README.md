# Roteamento de drone com energia dependente da carga

Modelo de otimização para entregas por drone em que **o consumo de energia depende do peso transportado**. Um drone parte de uma base, entrega vários pacotes na mesma viagem, volta para trocar a bateria e repete até atender todos os clientes. O objetivo é minimizar a distância total sem exceder a carga máxima nem a bateria em nenhuma viagem.

Trabalho acadêmico de Pesquisa Operacional — Bacharelado em Sistemas de Informação, IFMG Campus São João Evangelista.

## Sobre o problema

- 1 drone e 1 base, de onde todas as viagens partem e para onde voltam.
- Cada viagem sai com a bateria cheia e pode atender vários clientes.
- A troca de bateria na base é instantânea.
- Restrições por viagem: carga a bordo ≤ Q e energia gasta ≤ B.
- A energia de cada trecho é `k × distância × (massa do drone + carga a bordo)`. Como a carga diminui a cada entrega, **a ordem das entregas altera a energia**, mesmo com a mesma distância.

O problema é resolvido de forma exata por um modelo de Programação Linear Inteira Mista (PLIM), baseado na formulação de 2 índices de Cheng, Adulyasak e Rousseau (2020), com o modelo de energia de Marques e Arroyo (2025).

## Tecnologias

- Python 3
- [Gurobi](https://www.gurobi.com/) (`gurobipy`)
- [Matplotlib](https://matplotlib.org/) (figuras)

## Estrutura do projeto

| Arquivo | Função |
| --- | --- |
| `parametros.py` | Parâmetros físicos do drone e da bateria |
| `instancia.py` | Representação, leitura, gravação e geração de instâncias |
| `avaliador.py` | Cálculo de distância, energia e viabilidade de uma solução |
| `forca_bruta.py` | Solução exata por enumeração, para até 9 clientes |
| `plim.py` | Modelo PLIM resolvido com o Gurobi |
| `testar.py` | Validação: compara o PLIM com a força bruta |
| `exemplo.py` | Exemplo de uso com 10 clientes |
| `rodar_experimentos.py` | Experimentos computacionais completos, com saída em CSV |
| `analisar_resultados.py` | Tabelas (LaTeX), figuras e resumo a partir dos resultados |

## Como rodar localmente

```bash
git clone https://github.com/valdirneto34/roteamento-drone-energia-carga.git
cd roteamento-drone-energia-carga
pip install -r requirements.txt
python testar.py
python exemplo.py
```

### Licença do Gurobi

A instalação pelo `pip` inclui uma licença restrita, limitada a 2.000 variáveis e 2.000 restrições. Ela comporta este modelo até cerca de 25 clientes. Para instâncias maiores, é necessária uma licença completa; estudantes e professores podem obter uma [licença acadêmica gratuita](https://www.gurobi.com/academics).

## Validação

O `testar.py` confere o avaliador com uma conta feita à mão e compara o PLIM com a força bruta em 32 instâncias de 5 a 8 clientes, com duas baterias e dois objetivos. O valor ótimo coincide em todos os casos, e cada solução do Gurobi é recalculada pelo avaliador.

## Exemplo

Saída do `exemplo.py` (10 clientes, Q = 10 kg, bateria de 4 Ah):

```text
=== Objetivo: distancia | ótimo: True | gap: 0.00% | tempo: 0.4 s
Distância: 12408 m | Energia: 861354 J | Viagens: 3
  Viagem 1: base -> 2 -> 8 -> 4 -> base | carga 7.5 kg | bateria usada 99%
  Viagem 2: base -> 3 -> 7 -> 6 -> 9 -> base | carga 9.25 kg | bateria usada 84%
  Viagem 3: base -> 5 -> 1 -> 10 -> base | carga 8.5 kg | bateria usada 87%

=== 1 entrega por voo: distância 23565 m | energia 1417944 J | viagens 10
```

## Experimentos

```bash
python rodar_experimentos.py --rapido   # teste rápido: 16 execuções
python rodar_experimentos.py            # experimento completo: 144 execuções
```

O experimento completo combina 6 tamanhos (8 a 25 clientes), 3 instâncias por tamanho, 2 cargas máximas (5 e 10 kg), 2 baterias (4 e 8 Ah) e 2 objetivos (distância e energia), com tempo limite de 600 s por execução. Os resultados vão para `resultados/resultados.csv`, e a configuração do computador para `resultados/maquina.txt`. A execução pode ser interrompida e retomada.

Para o objetivo distância, cada viagem é percorrida no sentido de menor energia (`orientar_viagens`), o que não altera a distância. A coluna `energia_bruta_J` registra a energia antes desse ajuste.

Depois dos experimentos, o `analisar_resultados.py` gera as tabelas e as figuras do artigo:

```bash
python analisar_resultados.py
```

| Saída | Conteúdo |
| --- | --- |
| `resultados/tabelas/*.tex` | Tabelas em LaTeX: estudo de caso, desempenho, uma × várias entregas por voo e distância × energia |
| `resultados/figuras/*.pdf` e `*.png` | Rotas de menor distância × menor energia e uso da bateria |
| `resultados/resumo.txt` | Números citados no texto dos resultados |

## Resultados

As 144 execuções chegaram ao ótimo provado (gap máximo de 0,0082%), em 13,6 minutos no total, num Intel Core i7-10750H com 4 threads.

- **Uma × várias entregas por voo:** com Q = 10 kg, várias entregas por voo reduziram a distância total em 49,8% e a energia em 40,1%, em média. Com Q = 5 kg, as reduções foram de 20,4% e 16,9%.
- **Distância × energia:** conforme o cenário, a solução de menor distância gastou, em média, de 0,06% a 1,07% mais energia que a de menor energia. Sem orientar cada viagem no sentido mais econômico, essa diferença seria de 1,27% a 5,72%.
- **Bateria:** passar de 4 Ah para 8 Ah reduziu a distância total em apenas 0,15% (Q = 5 kg) e 2,32% (Q = 10 kg), em média.

![Rotas de menor distância e de menor energia](resultados/figuras/fig_rotas.png)

## Parâmetros

| Parâmetro | Valor |
| --- | --- |
| Massa do drone vazio | 10,1 kg |
| Arrasto aerodinâmico (r_z) | 3,5 |
| Eficiência energética (n_e) | 0,66 |
| Fator de segurança da bateria (f_sb) | 1,25 |
| Bateria | 319.680 J (4 Ah) ou 639.360 J (8 Ah), a 22,2 V |
| Pesos dos pacotes | 1 a 5 kg, de 0,25 em 0,25 kg |

Os valores seguem Marques e Arroyo (2025). A carga máxima Q é tratada como cenário (5 e 10 kg).

## Referências

- CHENG, C.; ADULYASAK, Y.; ROUSSEAU, L.-M. Drone routing with energy function: formulation and exact algorithm. *Transportation Research Part B: Methodological*, v. 139, p. 364–387, 2020. DOI: 10.1016/j.trb.2020.06.011.
- MARQUES, T. B.; ARROYO, J. E. C. Problema do caixeiro viajante com localização de estações de lançamento de drones. In: *Simpósio Brasileiro de Pesquisa Operacional (SBPO)*, 2025. DOI: 10.59254/sbpo-2025-212202.

## Autores

- Patrícia da Silva Costa  — [GitHub](https://github.com/Silv-Patricia)
- Valdir de Souza Carvalho Neto — [GitHub](https://github.com/valdirneto34)
