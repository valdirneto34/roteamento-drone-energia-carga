"""Gera as tabelas (LaTeX), as figuras (PDF e PNG) e um resumo dos resultados dos experimentos.

Lê resultados/resultados.csv e as instâncias em instancias/, e grava:
    resultados/tabelas/*.tex   tabelas prontas para \\input{...} no artigo
    resultados/figuras/*.pdf   figuras vetoriais para o artigo (e .png para conferência rápida)
    resultados/resumo.txt      números usados no texto da seção de resultados

Uso:
    python analisar_resultados.py
"""

import csv
import os
import statistics
from collections import defaultdict

import matplotlib
matplotlib.use("Agg")   # gera arquivos sem abrir janelas
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.ticker import FuncFormatter

from avaliador import avaliar
from instancia import Instancia

ARQ_CSV = os.path.join("resultados", "resultados.csv")
PASTA_INST = "instancias"
PASTA_TAB = os.path.join("resultados", "tabelas")
PASTA_FIG = os.path.join("resultados", "figuras")
ARQ_RESUMO = os.path.join("resultados", "resumo.txt")

INST_EXEMPLO = "n10_s1_Q10_4Ah"   # instância da tabela ilustrativa do artigo
INST_ROTAS = "n10_s1_Q10_8Ah"     # instância da figura de rotas (os dois objetivos dão soluções diferentes)

# Três primeiras cores da paleta categórica de referência (validadas para daltonismo).
# Estilos de linha e hachuras repetem a informação para impressão em tons de cinza.
CORES = ["#257de0", "#f47230", "#00b894"]
ESTILOS = ["-", "--", ":"]
TINTA = "#191919"
TINTA_SECUNDARIA = "#666666"
GRADE = "#d9d9d9"

plt.rcParams.update({
    "font.family": "serif",
    "font.serif": ["Times New Roman", "Times", "Nimbus Roman", "DejaVu Serif"],
    "mathtext.fontset": "stix",
    "font.size": 9,
    "axes.titlesize": 9,
    "axes.labelsize": 9,
    "legend.fontsize": 8,
    "xtick.labelsize": 8,
    "ytick.labelsize": 8,
    "axes.edgecolor": TINTA_SECUNDARIA,
    "axes.labelcolor": TINTA,
    "xtick.color": TINTA_SECUNDARIA,
    "ytick.color": TINTA_SECUNDARIA,
    "text.color": TINTA,
    "pdf.fonttype": 42,   # fontes embutidas como TrueType no PDF
})


# ----------------------------------------------------------------------------
# Utilidades
# ----------------------------------------------------------------------------

def br(valor, casas=1):
    """Formata um número no padrão brasileiro: ponto nos milhares e vírgula nos decimais.

    Exemplo: br(12407.69, 1) -> "12.407,7".
    """
    texto = f"{valor:,.{casas}f}"
    return texto.replace(",", "X").replace(".", ",").replace("X", ".")


def formatador_br(casas=0):
    """Formatador de eixo do matplotlib com vírgula decimal."""
    return FuncFormatter(lambda x, _pos: br(x, casas))


def media(valores):
    return statistics.mean(valores)


def ler_resultados():
    """Lê o CSV dos experimentos e converte as colunas numéricas.

    Retorna:
        Lista de dicionários, um por execução.

    Exceções:
        ValueError: se alguma execução não tiver solução (colunas vazias).
    """
    inteiros = ["n", "semente", "n_variaveis", "n_restricoes", "n_viagens", "viagens_1voo"]
    reais = ["Q_kg", "B_J", "custo", "limitante", "gap_%", "tempo_s", "distancia_m", "energia_J",
             "energia_bruta_J", "bateria_max_%", "dist_1voo_m", "energia_1voo_J",
             "reducao_dist_%", "reducao_energia_%"]
    linhas = []
    with open(ARQ_CSV, newline="", encoding="utf-8") as arq:
        for linha in csv.DictReader(arq):
            if not linha["distancia_m"]:
                raise ValueError(f"Execução sem solução: {linha['instancia']} ({linha['objetivo']})")
            for c in inteiros:
                linha[c] = int(linha[c])
            for c in reais:
                linha[c] = float(linha[c])
            linha["otimo"] = linha["otimo"] == "True"
            linha["viavel_avaliador"] = linha["viavel_avaliador"] == "True"
            linha["viagens"] = [[int(c) for c in rota.split("-")] for rota in linha["viagens"].split("|")]
            linhas.append(linha)
    return linhas


def pares_de_objetivos(linhas):
    """Agrupa as execuções por instância: {nome: {"distancia": linha, "energia": linha}}."""
    pares = defaultdict(dict)
    for r in linhas:
        pares[r["instancia"]][r["objetivo"]] = r
    return pares


def salvar_tabela(nome, texto):
    with open(os.path.join(PASTA_TAB, nome), "w", encoding="utf-8") as arq:
        arq.write(texto)


def sequencia_latex(rota):
    """Converte [2, 8, 4] em "$0 \\rightarrow 2 \\rightarrow 8 \\rightarrow 4 \\rightarrow 0$"."""
    return "$" + r" \rightarrow ".join(map(str, [0] + rota + [0])) + "$"


# ----------------------------------------------------------------------------
# Tabelas
# ----------------------------------------------------------------------------

def tabela_desempenho(linhas):
    """Tabela do desempenho do PLIM: tamanho do modelo e tempo de solução por n e Q."""
    tempos = defaultdict(list)
    tamanho = {}
    for r in linhas:
        tempos[(r["n"], r["Q_kg"])].append(r["tempo_s"])
        tamanho[r["n"]] = (r["n_variaveis"], r["n_restricoes"])
    otimos = sum(r["otimo"] for r in linhas)
    cargas = sorted({r["Q_kg"] for r in linhas})
    por_celula = len(linhas) // len(tempos)

    frase_otimo = ("todas atingiram o ótimo provado" if otimos == len(linhas)
                   else f"{otimos} de {len(linhas)} atingiram o ótimo provado")
    corpo = []
    for n in sorted(tamanho):
        celulas = []
        for Q in cargas:
            t = tempos[(n, Q)]
            celulas += [br(media(t), 2), br(max(t), 2)]
        corpo.append(f"        {n} & {br(tamanho[n][0], 0)} & {br(tamanho[n][1], 0)} & " + " & ".join(celulas) + r" \\")

    cabecalho_q = " & ".join(rf"\multicolumn{{2}}{{c}}{{$Q = {br(Q, 0)}$~kg}}" for Q in cargas)
    regras = " ".join(rf"\cmidrule(lr){{{4 + 2 * k}-{5 + 2 * k}}}" for k in range(len(cargas)))
    subcab = " & ".join(["Média", "Máximo"] * len(cargas))
    texto = rf"""\begin{{table}}[ht]
    \centering
    \caption{{Tamanho do modelo e tempo de solução (s) do PLIM por número de clientes ($n$) e carga máxima ($Q$). Cada célula de tempo resume {por_celula} execuções (3 instâncias, 2 baterias e 2 objetivos); {frase_otimo}.}}
    \label{{tab:desempenho}}
    \footnotesize
    \begin{{tabular}}{{@{{}}rrr{"rr" * len(cargas)}@{{}}}}
        \toprule
        & & & {cabecalho_q} \\
        {regras}
        $n$ & Variáveis & Restrições & {subcab} \\
        \midrule
{chr(10).join(corpo)}
        \bottomrule
    \end{{tabular}}
\end{{table}}
"""
    salvar_tabela("tab_desempenho.tex", texto)


def tabela_uma_varias(linhas):
    """Tabela da comparação entre uma entrega por voo e várias entregas por voo (objetivo distância)."""
    grupos = defaultdict(list)
    for r in linhas:
        if r["objetivo"] == "distancia":
            grupos[(r["n"], r["Q_kg"])].append(r)
    cargas = sorted({Q for (_n, Q) in grupos})
    tamanhos = sorted({n for (n, _Q) in grupos})
    por_celula = len(next(iter(grupos.values())))

    corpo = []
    for n in tamanhos:
        celulas = []
        for Q in cargas:
            g = grupos[(n, Q)]
            celulas += [br(media(r["n_viagens"] for r in g), 1),
                        br(media(r["reducao_dist_%"] for r in g), 1),
                        br(media(r["reducao_energia_%"] for r in g), 1)]
        corpo.append(f"        {n} & " + " & ".join(celulas) + r" \\")

    cabecalho_q = " & ".join(rf"\multicolumn{{3}}{{c}}{{$Q = {br(Q, 0)}$~kg}}" for Q in cargas)
    regras = " ".join(rf"\cmidrule(lr){{{2 + 3 * k}-{4 + 3 * k}}}" for k in range(len(cargas)))
    subcab = " & ".join(["Viagens", "Dist. (\\%)", "Energia (\\%)"] * len(cargas))
    texto = rf"""\begin{{table}}[ht]
    \centering
    \caption{{Várias entregas por voo em relação a uma entrega por voo (objetivo distância). Viagens: número médio de viagens com várias entregas por voo (com uma entrega por voo, são $n$ viagens). Dist. e Energia: redução média da distância e da energia totais. Cada célula resume {por_celula} execuções (3 instâncias e 2 baterias).}}
    \label{{tab:uma_varias}}
    \footnotesize
    \begin{{tabular}}{{@{{}}r{"rrr" * len(cargas)}@{{}}}}
        \toprule
        & {cabecalho_q} \\
        {regras}
        $n$ & {subcab} \\
        \midrule
{chr(10).join(corpo)}
        \bottomrule
    \end{{tabular}}
\end{{table}}
"""
    salvar_tabela("tab_uma_varias.tex", texto)


def comparacao_objetivos(linhas):
    """Compara, para cada instância, a solução de menor distância com a de menor energia.

    Retorna:
        Dicionário {(Q, bateria): lista de dicionários com as diferenças de cada instância}.
    """
    grupos = defaultdict(list)
    for d in pares_de_objetivos(linhas).values():
        D, E = d["distancia"], d["energia"]
        grupos[(D["Q_kg"], D["bateria"])].append({
            "n": D["n"],
            "energia_extra": 100 * (D["energia_J"] / E["energia_J"] - 1),
            "distancia_extra": 100 * (E["distancia_m"] / D["distancia_m"] - 1),
            "energia_extra_bruta": 100 * (D["energia_bruta_J"] / E["energia_J"] - 1),
            "diferentes": (abs(D["energia_J"] - E["energia_J"]) > 1e-3
                           or abs(D["distancia_m"] - E["distancia_m"]) > 1e-3),
        })
    return grupos


def tabela_distancia_energia(linhas):
    """Tabela da comparação entre os objetivos distância e energia, por carga máxima e bateria."""
    grupos = comparacao_objetivos(linhas)
    por_linha = len(next(iter(grupos.values())))
    corpo = []
    for (Q, bat) in sorted(grupos):
        g = grupos[(Q, bat)]
        ee = [x["energia_extra"] for x in g]
        dd = [x["distancia_extra"] for x in g]
        eb = [x["energia_extra_bruta"] for x in g]
        corpo.append(
            f"        {br(Q, 0)} & {bat.replace('Ah', '~Ah')} & {sum(x['diferentes'] for x in g)} de {len(g)} & "
            f"{br(media(ee), 2)} & {br(max(ee), 2)} & {br(media(dd), 2)} & {br(max(dd), 2)} & {br(media(eb), 2)} \\\\")
    texto = rf"""\begin{{table}}[ht]
    \centering
    \caption{{Objetivo distância \textit{{versus}} objetivo energia. Energia extra: quanto a solução de menor distância gasta a mais que a de menor energia. Distância extra: quanto a solução de menor energia percorre a mais que a de menor distância. Sem orientação: energia extra da solução de menor distância antes de orientar cada viagem no sentido mais econômico. Cada linha resume {por_linha} instâncias (6 tamanhos e 3 sementes).}}
    \label{{tab:dist_energia}}
    \footnotesize
    \begin{{tabular}}{{@{{}}rlcrrrrr@{{}}}}
        \toprule
        & & Soluções & \multicolumn{{2}}{{c}}{{Energia extra (\%)}} & \multicolumn{{2}}{{c}}{{Distância extra (\%)}} & Sem orientação \\
        \cmidrule(lr){{4-5}} \cmidrule(lr){{6-7}}
        $Q$ (kg) & Bateria & diferentes & Média & Máximo & Média & Máximo & Média (\%) \\
        \midrule
{chr(10).join(corpo)}
        \bottomrule
    \end{{tabular}}
\end{{table}}
"""
    salvar_tabela("tab_dist_energia.tex", texto)


def tabela_exemplo(linhas):
    """Tabela da solução ótima detalhada da instância ilustrativa (objetivo distância)."""
    r = next(x for x in linhas if x["instancia"] == INST_EXEMPLO and x["objetivo"] == "distancia")
    inst = Instancia.ler(os.path.join(PASTA_INST, f"{INST_EXEMPLO}.json"))
    av = avaliar(inst, r["viagens"])
    corpo = []
    for v, det in enumerate(av["viagens"], start=1):
        corpo.append(f"        {v} & {sequencia_latex(det['rota'])} & {br(det['carga_kg'], 2)} & "
                     f"{br(det['distancia_m'], 1)} & {br(det['energia_J'], 0)} & {br(det['bateria_usada_%'], 1)} \\\\")
    carga_total = sum(inst.pesos[c] for c in inst.clientes())
    bat = r["bateria"].replace("Ah", "~Ah")
    texto = rf"""\begin{{table}}[ht]
    \centering
    \caption{{Solução ótima detalhada da instância ilustrativa ($n = {inst.n}$, $Q = {br(inst.Q, 0)}$~kg, bateria de {bat}).}}
    \label{{tab:exemplo}}
    \footnotesize
    \begin{{tabular}}{{@{{}}clrrrr@{{}}}}
        \toprule
        \textbf{{Viagem}} & \textbf{{Sequência de visitas}} & \textbf{{Carga (kg)}} & \textbf{{Dist. (m)}} & \textbf{{Energia (J)}} & \textbf{{Bateria (\%)}} \\
        \midrule
{chr(10).join(corpo)}
        \midrule
        \textbf{{Total}} & \textbf{{{av['n_viagens']} viagens (várias entregas)}} & \textbf{{{br(carga_total, 2)}}} & \textbf{{{br(av['distancia_m'], 1)}}} & \textbf{{{br(av['energia_J'], 0)}}} & -- \\
        \textit{{Ref.}} & \textit{{{r['viagens_1voo']} viagens (1 entrega por voo)}} & \textit{{{br(carga_total, 2)}}} & \textit{{{br(r['dist_1voo_m'], 1)}}} & \textit{{{br(r['energia_1voo_J'], 0)}}} & -- \\
        \bottomrule
    \end{{tabular}}
\end{{table}}
"""
    salvar_tabela("tab_exemplo.tex", texto)


# ----------------------------------------------------------------------------
# Figuras
# ----------------------------------------------------------------------------

def salvar_figura(fig, nome):
    for ext in ("pdf", "png"):
        fig.savefig(os.path.join(PASTA_FIG, f"{nome}.{ext}"), dpi=300, bbox_inches="tight")
    plt.close(fig)


def desenhar_rotas(ax, inst, viagens, titulo):
    """Desenha a base, os clientes e as viagens (com setas no sentido do voo) em um painel."""
    av = avaliar(inst, viagens)
    xy = [(x / 1000, y / 1000) for (x, y) in inst.coords]   # metros -> km

    handles = []
    for v, det in enumerate(av["viagens"]):
        cor, estilo = CORES[v % len(CORES)], ESTILOS[v % len(ESTILOS)]
        pontos = [0] + det["rota"] + [0]
        for a, b in zip(pontos, pontos[1:]):
            ax.annotate("", xy=xy[b], xytext=xy[a], zorder=2,
                        arrowprops=dict(arrowstyle="-|>", color=cor, lw=1.4, linestyle=estilo,
                                        shrinkA=6, shrinkB=6, mutation_scale=9))
        handles.append(Line2D([0], [0], color=cor, lw=1.4, linestyle=estilo,
                              label=f"Viagem {v + 1}: {br(det['carga_kg'], 2)} kg; "
                                    f"{br(det['bateria_usada_%'], 1)}% da bateria"))

    for c in inst.clientes():
        ax.plot(*xy[c], "o", ms=9, mfc="white", mec=TINTA, mew=0.8, zorder=3)
        ax.text(*xy[c], str(c), ha="center", va="center", fontsize=6.5, zorder=4)
    ax.plot(*xy[0], "s", ms=8, color=TINTA, zorder=3)
    handles.append(Line2D([0], [0], marker="s", ms=6, color=TINTA, linestyle="none", label="Base"))

    ax.set_title(titulo + f"\n{br(av['distancia_m'], 1)} m; {br(av['energia_J'], 0)} J")
    ax.set_aspect("equal")
    ax.set_xlabel("x (km)")
    ax.xaxis.set_major_formatter(formatador_br(1))
    ax.yaxis.set_major_formatter(formatador_br(1))
    ax.grid(color=GRADE, lw=0.5)
    ax.set_axisbelow(True)
    for lado in ("top", "right"):
        ax.spines[lado].set_visible(False)
    ax.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.5, -0.17), frameon=False,
              handlelength=2.6)


def figura_rotas(linhas):
    """Figura com as rotas de menor distância e de menor energia de uma mesma instância."""
    inst = Instancia.ler(os.path.join(PASTA_INST, f"{INST_ROTAS}.json"))
    sol = {r["objetivo"]: r["viagens"] for r in linhas if r["instancia"] == INST_ROTAS}
    fig, eixos = plt.subplots(1, 2, figsize=(6.0, 3.9), sharey=True)
    desenhar_rotas(eixos[0], inst, sol["distancia"], "(a) Menor distância")
    desenhar_rotas(eixos[1], inst, sol["energia"], "(b) Menor energia")
    eixos[0].set_ylabel("y (km)")
    fig.tight_layout()
    salvar_figura(fig, "fig_rotas")


def figura_bateria(linhas):
    """Figura do uso da bateria na viagem mais exigente, por n, carga máxima e bateria."""
    grupos = defaultdict(list)
    for r in linhas:
        if r["objetivo"] == "distancia":
            grupos[(r["Q_kg"], r["bateria"], r["n"])].append(r["bateria_max_%"])
    cargas = sorted({k[0] for k in grupos})
    baterias = sorted({k[1] for k in grupos}, key=lambda b: float(b.replace("Ah", "")))
    tamanhos = sorted({k[2] for k in grupos})

    fig, eixos = plt.subplots(1, len(cargas), figsize=(6.0, 2.9), sharey=True)
    largura = 0.38
    for ax, Q in zip(eixos, cargas):
        for k, bat in enumerate(baterias):
            xs = [i + (k - (len(baterias) - 1) / 2) * largura for i in range(len(tamanhos))]
            ys = [media(grupos[(Q, bat, n)]) for n in tamanhos]
            ax.bar(xs, ys, width=largura, color=CORES[k], edgecolor="white", linewidth=1,
                   hatch="////" if k == 1 else None, label=bat.replace("Ah", " Ah"), zorder=2)
        ax.axhline(100, color=TINTA_SECUNDARIA, lw=0.8, linestyle="--", zorder=1)
        ax.set_title(f"$Q$ = {br(Q, 0)} kg")
        ax.set_xticks(range(len(tamanhos)), [str(n) for n in tamanhos])
        ax.set_xlabel("Número de clientes ($n$)")
        ax.set_ylim(0, 110)
        ax.grid(axis="y", color=GRADE, lw=0.5)
        ax.set_axisbelow(True)
        for lado in ("top", "right"):
            ax.spines[lado].set_visible(False)
    eixos[0].set_ylabel("Bateria usada na viagem\nmais exigente (%)")
    eixos[0].text(len(tamanhos) - 0.5, 101.5, "limite da bateria", ha="right", va="bottom",
                  fontsize=7, color=TINTA_SECUNDARIA)
    handles, rotulos = eixos[0].get_legend_handles_labels()
    fig.legend(handles, rotulos, title="Bateria", loc="lower center", ncol=len(baterias),
               bbox_to_anchor=(0.5, 0.0), frameon=False)
    fig.tight_layout(rect=(0, 0.12, 1, 1))
    salvar_figura(fig, "fig_bateria")


# ----------------------------------------------------------------------------
# Resumo em texto
# ----------------------------------------------------------------------------

def resumo(linhas):
    """Escreve em resultados/resumo.txt os números que o texto dos resultados cita."""
    L = []
    tempos = [r["tempo_s"] for r in linhas]
    L.append("== Execuções")
    L.append(f"Total: {len(linhas)}; ótimo provado: {sum(r['otimo'] for r in linhas)}; "
             f"aprovadas pelo avaliador: {sum(r['viavel_avaliador'] for r in linhas)}")
    L.append(f"Gap máximo: {br(max(r['gap_%'] for r in linhas), 4)}%")
    L.append(f"Tempo total: {br(sum(tempos) / 60, 1)} min; maior tempo: {br(max(tempos), 2)} s")

    L.append("\n== Tempo médio por carga máxima e bateria (s)")
    g = defaultdict(list)
    for r in linhas:
        g[(r["Q_kg"], r["bateria"])].append(r["tempo_s"])
    for k in sorted(g):
        L.append(f"Q = {br(k[0], 0)} kg, {k[1]}: média {br(media(g[k]), 2)} s, máximo {br(max(g[k]), 2)} s")

    L.append("\n== Várias entregas x 1 entrega por voo (objetivo distância)")
    g = defaultdict(list)
    for r in linhas:
        if r["objetivo"] == "distancia":
            g[r["Q_kg"]].append(r)
    for Q in sorted(g):
        rd = [r["reducao_dist_%"] for r in g[Q]]
        re_ = [r["reducao_energia_%"] for r in g[Q]]
        L.append(f"Q = {br(Q, 0)} kg: redução da distância de {br(min(rd))}% a {br(max(rd))}% "
                 f"(média {br(media(rd))}%); da energia de {br(min(re_))}% a {br(max(re_))}% (média {br(media(re_))}%)")

    L.append("\n== Distância x energia")
    for (Q, bat), lista in sorted(comparacao_objetivos(linhas).items()):
        L.append(f"Q = {br(Q, 0)} kg, {bat}: soluções diferentes em {sum(x['diferentes'] for x in lista)} de {len(lista)}; "
                 f"energia extra média {br(media(x['energia_extra'] for x in lista), 2)}% "
                 f"(sem orientação {br(media(x['energia_extra_bruta'] for x in lista), 2)}%)")

    L.append("\n== Bateria 8 Ah x 4 Ah (objetivo distância, mesmas instâncias)")
    por_chave = {(r["n"], r["semente"], r["Q_kg"], r["bateria"]): r for r in linhas if r["objetivo"] == "distancia"}
    for Q in sorted({k[2] for k in por_chave}):
        red, v4, v8, b4, b8 = [], [], [], [], []
        for (n, s, q, bat), r4 in por_chave.items():
            if q != Q or bat != "4Ah":
                continue
            r8 = por_chave[(n, s, q, "8Ah")]
            red.append(100 * (1 - r8["distancia_m"] / r4["distancia_m"]))
            v4.append(r4["n_viagens"]); v8.append(r8["n_viagens"])
            b4.append(r4["bateria_max_%"]); b8.append(r8["bateria_max_%"])
        L.append(f"Q = {br(Q, 0)} kg: a bateria de 8 Ah reduz a distância em {br(min(red), 2)}% a {br(max(red), 2)}% "
                 f"(média {br(media(red), 2)}%); viagens em média {br(media(v4), 2)} (4 Ah) e {br(media(v8), 2)} (8 Ah); "
                 f"bateria usada na viagem mais exigente, em média, {br(media(b4))}% (4 Ah) e {br(media(b8))}% (8 Ah)")

    with open(ARQ_RESUMO, "w", encoding="utf-8") as arq:
        arq.write("\n".join(L) + "\n")
    print("\n".join(L))


def main():
    """Gera todas as tabelas, figuras e o resumo."""
    os.makedirs(PASTA_TAB, exist_ok=True)
    os.makedirs(PASTA_FIG, exist_ok=True)
    linhas = ler_resultados()
    tabela_desempenho(linhas)
    tabela_uma_varias(linhas)
    tabela_distancia_energia(linhas)
    tabela_exemplo(linhas)
    figura_rotas(linhas)
    figura_bateria(linhas)
    resumo(linhas)
    print(f"\nTabelas em {PASTA_TAB}, figuras em {PASTA_FIG} e resumo em {ARQ_RESUMO}.")


if __name__ == "__main__":
    main()
