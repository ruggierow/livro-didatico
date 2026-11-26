#!/usr/bin/env python3
"""Simulador DIDÁTICO do placar (CDC 6600) e do algoritmo de Tomasulo (IBM 360/91),
usado para gerar, com uma convenção única, as tabelas ciclo a ciclo do cap. 12
(exemplos e gabaritos dos exercícios de execução manual).

Convenções (as do livro; seguem as de Hennessy e Patterson):
  * Uma instrução é emitida por ciclo, em ordem.
  * Latências de execução (ciclos): fld 2, fadd.d/fsub.d 2, fmul.d 10, fdiv.d 40.
  * Um evento num ciclo c só é visto por outro estágio a partir do ciclo c+1,
    com UMA exceção no Tomasulo: a emissão captura um valor que passa pelo CDB no
    mesmo ciclo (como nos slides do autor, ciclo 4).
  * Uma unidade (placar) ou estação (Tomasulo) liberada pela escrita no ciclo c
    recebe nova instrução no ciclo c+1.
  * Placar: unidades Integer (loads), Mult1, Mult2, Add, Divide; emissão para em
    conflito estrutural ou WAW; leitura dos operandos quando não há RAW pendente;
    escrita para enquanto houver WAR (alguém que ainda não leu o registrador).
  * Tomasulo: Load1-3, Add1-3, Mult1-2 (mult e div), um CDB (prioridade à
    instrução mais antiga); a execução começa no ciclo seguinte ao da chegada do
    último operando.
  * ROB opcional (Tomasulo): efetivação em ordem, uma por ciclo, no ciclo seguinte
    ao da escrita.

ATENÇÃO: é um programa de TERMINAL. A saída é só texto na tela: ele não abre
janela e NÃO gera planilha. As planilhas do site (uma aba por ciclo) foram
produzidas a partir dele por outro programa, planilhas_placar_tomasulo.py.

Uso (no Terminal, na pasta onde está este arquivo):
  python3 placar_tomasulo.py     imprime os ciclos de cada instrução nos dois
                                 exemplos do livro, no placar e no Tomasulo
Colunas: I = emissão; R = leitura dos operandos (placar); X = execução;
         W = escrita do resultado; C = efetivação (Tomasulo com ROB).
Para mudar o programa ou as latências, edite EXEMPLO, RENOMEIA e LAT abaixo.
"""
import re

LAT = {"fld": 2, "fadd.d": 2, "fsub.d": 2, "fmul.d": 10, "fdiv.d": 40}


def decodifica(txt):
    """'fld f6,34(x2)' -> (op, dest, [fontes FP], texto)"""
    op, resto = txt.split(None, 1)
    args = [a.strip() for a in resto.split(",")]
    if op == "fld":
        m = re.match(r"(-?\d+)\((x\d+)\)", args[1])
        return dict(op=op, d=args[0], s=[], end=(m.group(1), m.group(2)), txt=txt)
    return dict(op=op, d=args[0], s=args[1:3], txt=txt)


# ---------------------------------------------------------------- placar
UF_PLACAR = ["Integer", "Mult1", "Mult2", "Add", "Divide"]


def classe_placar(op):
    return {"fld": ["Integer"], "fadd.d": ["Add"], "fsub.d": ["Add"],
            "fmul.d": ["Mult1", "Mult2"], "fdiv.d": ["Divide"]}[op]


def placar(programa, lat=LAT, ate=None):
    ins = [decodifica(t) for t in programa]
    n = len(ins)
    I, R, X, W = [None] * n, [None] * n, [None] * n, [None] * n
    uf_de = [None] * n
    prod = [dict() for _ in range(n)]      # fonte -> índice do produtor (na emissão)
    prox, c = 0, 0
    estados = {}
    while (any(w is None for w in W)) and c < 2000:
        c += 1
        # o que cada estágio vê: eventos de ciclos < c
        def ocupada(u):
            return any(uf_de[i] == u and I[i] is not None and I[i] < c and
                       (W[i] is None or W[i] >= c) for i in range(n))

        def ativa_escreve(reg):
            return any(I[i] is not None and I[i] < c and (W[i] is None or W[i] >= c)
                       and ins[i]["d"] == reg for i in range(n))
        # escrita
        for i in range(n):
            if W[i] is None and X[i] is not None and X[i] < c:
                d = ins[i]["d"]
                war = any(I[k] is not None and I[k] < c and k != i and
                          (R[k] is None or R[k] >= c) and d in ins[k]["s"] and
                          prod[k].get(d) != i and
                          (prod[k].get(d) is None or W[prod[k][d]] is not None and W[prod[k][d]] < c)
                          for k in range(n))
                if not war:
                    W[i] = c
        # execução (término)
        for i in range(n):
            if X[i] is None and R[i] is not None and R[i] + lat[ins[i]["op"]] == c:
                X[i] = c
        # leitura dos operandos
        for i in range(n):
            if R[i] is None and I[i] is not None and I[i] < c:
                if all(p is None or (W[p] is not None and W[p] < c) for p in prod[i].values()):
                    R[i] = c
        # emissão
        if prox < n:
            j = ins[prox]
            livres = [u for u in classe_placar(j["op"]) if not ocupada(u)]
            if livres and not ativa_escreve(j["d"]):
                I[prox] = c
                uf_de[prox] = livres[0]
                for s in j["s"]:
                    p = [i for i in range(prox) if ins[i]["d"] == s and
                         (W[i] is None or W[i] >= c)]
                    prod[prox][s] = p[-1] if p else None
                prox += 1
        estados[c] = dict(I=I[:], R=R[:], X=X[:], W=W[:])
    return dict(ins=ins, I=I, R=R, X=X, W=W, uf=uf_de, prod=prod, estados=estados,
                total=max(W))


def retrato_placar(res, c, lat=LAT):
    """As três tabelas do placar ao FIM do ciclo c."""
    ins, uf, prod = res["ins"], res["uf"], res["prod"]
    e = res["estados"][c]
    I, R, X, W = e["I"], e["R"], e["X"], e["W"]
    n = len(ins)
    ativa = lambda i: I[i] is not None and I[i] <= c and (W[i] is None or W[i] > c)
    linhas_uf = []
    for u in UF_PLACAR:
        i = next((k for k in range(n) if uf[k] == u and ativa(k)), None)
        if i is None:
            linhas_uf.append((u, "não", "", "", "", "", "", "", "", "", ""))
            continue
        j = ins[i]
        fj, fk = (j["s"] + ["", ""])[:2] if j["op"] != "fld" else ("", j["end"][1])
        def q(s):
            p = prod[i].get(s)
            return uf[p] if p is not None and (W[p] is None or W[p] > c) else ""
        def rdy(s, eh_int=False):
            if eh_int:
                return "sim" if R[i] is None or R[i] > c else "não"
            if R[i] is not None and R[i] <= c:
                return "não"          # já leu: Rj/Rk voltam a não
            return "não" if q(s) else "sim"
        qj, qk = (q(fj), q(fk)) if j["op"] != "fld" else ("", "")
        rj = rdy(fj) if fj else ""
        rk = rdy(fk, j["op"] == "fld")
        tempo = ""
        if R[i] is not None and R[i] <= c and (X[i] is None or X[i] >= c):
            tempo = str(R[i] + lat[j["op"]] - c)
        linhas_uf.append((u, "sim", j["op"], j["d"], fj, fk, qj, qk, rj, rk, tempo))
    regs = {}
    for i in range(n):
        if ativa(i):
            regs[ins[i]["d"]] = uf[i]
    return linhas_uf, regs


# -------------------------------------------------------------- Tomasulo
def classe_tom(op):
    return {"fld": ["Load1", "Load2", "Load3"], "fadd.d": ["Add1", "Add2", "Add3"],
            "fsub.d": ["Add1", "Add2", "Add3"],
            "fmul.d": ["Mult1", "Mult2"], "fdiv.d": ["Mult1", "Mult2"]}[op]


def tomasulo(programa, lat=LAT, n_cdb=1, rob=False, estacoes=None):
    ins = [decodifica(t) for t in programa]
    n = len(ins)
    cls = estacoes or classe_tom
    I, S, X, W = [None] * n, [None] * n, [None] * n, [None] * n
    rs = [None] * n
    fonte = [dict() for _ in range(n)]   # reg -> ('V', None) ou ('Q', produtor)
    prox, c = 0, 0
    estados = {}
    while any(w is None for w in W) and c < 2000:
        c += 1
        # escrita (CDB): quem terminou antes de c, mais antigos primeiro
        prontos = [i for i in range(n) if W[i] is None and X[i] is not None and X[i] < c]
        for i in sorted(prontos)[:n_cdb]:
            W[i] = c
        # início/fim de execução
        for i in range(n):
            if S[i] is None and I[i] is not None and I[i] < c:
                if all(t == "V" or (W[p] is not None and W[p] < c)
                       for t, p in fonte[i].values()):
                    S[i] = c
            if S[i] is not None and X[i] is None and S[i] + lat[ins[i]["op"]] - 1 == c:
                X[i] = c
        # emissão (vê as escritas deste ciclo)
        if prox < n:
            j = ins[prox]
            ocup = {rs[i] for i in range(n) if I[i] is not None and (W[i] is None or W[i] >= c)}
            livres = [e for e in cls(j["op"]) if e not in ocup]
            if livres:
                I[prox] = c
                rs[prox] = livres[0]
                for s in j["s"]:
                    p = [i for i in range(prox) if ins[i]["d"] == s]
                    if p and (W[p[-1]] is None or W[p[-1]] > c):
                        fonte[prox][s] = ("Q", p[-1])
                    else:
                        fonte[prox][s] = ("V", p[-1] if p else None)
                prox += 1
        estados[c] = dict(I=I[:], S=S[:], X=X[:], W=W[:])
    C = None
    if rob:
        C, ult = [None] * n, 0
        for i in range(n):
            C[i] = max(W[i] + 1, ult + 1)
            ult = C[i]
    return dict(ins=ins, I=I, S=S, X=X, W=W, rs=rs, fonte=fonte, estados=estados,
                C=C, total=max(C) if rob else max(W))


def retrato_tomasulo(res, c, lat=LAT):
    """Estações, buffers de load e estado dos registradores ao FIM do ciclo c.
    Valores: R(fN) = lido do banco na emissão; vK = resultado da instrução K
    (capturado no CDB). Tags: o nome da estação produtora.
    Linha: (nome, ocupada, op, Vj, Vk, Qj, Qk, endereço, tempo restante)."""
    ins, rs, fonte = res["ins"], res["rs"], res["fonte"]
    e = res["estados"][c]
    I, S, X, W = e["I"], e["S"], e["X"], e["W"]
    n = len(ins)
    ativa = lambda i: I[i] is not None and I[i] <= c and (W[i] is None or W[i] > c)
    linhas = []
    for nome in ["Load1", "Load2", "Load3", "Add1", "Add2", "Add3", "Mult1", "Mult2"]:
        i = next((k for k in range(n) if rs[k] == nome and ativa(k)), None)
        if i is None:
            linhas.append((nome, "não", "", "", "", "", "", "", ""))
            continue
        j = ins[i]
        tempo = ""
        if S[i] is not None and S[i] <= c and (X[i] is None or X[i] >= c):
            tempo = str(S[i] + lat[j["op"]] - 1 - c)
        if j["op"] == "fld":
            linhas.append((nome, "sim", j["op"], "", "", "", "",
                           f"{j['end'][0]}+{j['end'][1]}", tempo))
            continue
        cols = []
        for s in j["s"]:
            t, p = fonte[i][s]
            if t == "V":
                cols.append((f"v{p+1}" if p is not None else f"R({s})", ""))
            elif W[p] is not None and W[p] <= c:
                cols.append((f"v{p+1}", ""))
            else:
                cols.append(("", rs[p]))
        (vj, qj), (vk, qk) = cols
        linhas.append((nome, "sim", j["op"], vj, vk, qj, qk, "", tempo))
    regs = {}
    for i in range(n):
        if ativa(i):
            regs[ins[i]["d"]] = rs[i]
    return linhas, regs


EXEMPLO = ["fld f6,32(x2)", "fld f2,40(x3)", "fmul.d f0,f2,f4",
           "fsub.d f8,f6,f2", "fdiv.d f10,f0,f6", "fadd.d f6,f8,f2"]
RENOMEIA = ["fdiv.d f0,f2,f4", "fadd.d f6,f0,f8", "fmul.d f8,f10,f12",
            "fld f6,0(x1)"]


def tabela(res, alg):
    for k, j in enumerate(res["ins"]):
        if alg == "placar":
            print(f"  {j['txt']:20s} I={res['I'][k]:>3} R={res['R'][k]:>3} "
                  f"X={res['X'][k]:>3} W={res['W'][k]:>3}  ({res['uf'][k]})")
        else:
            c = f" C={res['C'][k]:>3}" if res["C"] else ""
            print(f"  {j['txt']:20s} I={res['I'][k]:>3} X={res['S'][k]:>3}-{res['X'][k]:<3} "
                  f"W={res['W'][k]:>3}{c}  ({res['rs'][k]})")
    print("  total:", res["total"])


if __name__ == "__main__":
    for nome, prog in [("EXEMPLO", EXEMPLO), ("RENOMEIA", RENOMEIA)]:
        print("=====", nome, "placar")
        tabela(placar(prog), "placar")
        print("=====", nome, "Tomasulo (+ROB)")
        tabela(tomasulo(prog, rob=True), "tom")
    print()
    print("(Saída só no terminal: este programa não gera planilha. As planilhas do site,")
    print(" uma aba por ciclo, foram geradas a partir dele por planilhas_placar_tomasulo.py.)")
