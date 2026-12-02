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
  python3 placar_tomasulo.py meu_programa.txt
                                 o mesmo para o SEU programa, escrito num arquivo
                                 de texto, uma instrução por linha (veja LEIA-ME.md)
  python3 placar_tomasulo.py meu_programa.txt --lat fmul.d=6,fdiv.d=20
                                 muda as latências citadas (as outras ficam com
                                 os valores do livro)
Instruções aceitas: fld, fadd.d, fsub.d, fmul.d, fdiv.d (registradores f0..f31;
a base do fld é x0..x31). Comentários começam com #.
Colunas: I = emissão; R = leitura dos operandos (placar); X = execução;
         W = escrita do resultado; C = efetivação (Tomasulo com ROB).
"""
import re
import sys

LAT = {"fld": 2, "fadd.d": 2, "fsub.d": 2, "fmul.d": 10, "fdiv.d": 40}


# ------------------------------------------------- leitura do programa do usuário
class ErroPrograma(Exception):
    """Erro no programa ou nas opções, com uma mensagem para o usuário."""


_FREG = re.compile(r"f([0-9]|[12][0-9]|3[01])$")
_XREG = re.compile(r"x([0-9]|[12][0-9]|3[01])$")
_MEM = re.compile(r"(-?\d+)\((\w+)\)$")


def le_programa(texto):
    """Texto com uma instrução por linha (comentários com #) -> lista de instruções
    no formato do livro ("fmul.d f0,f2,f4", "fld f6,32(x2)").  Um erro levanta
    ErroPrograma com o número da linha."""
    prog = []
    for n, linha in enumerate(texto.splitlines(), 1):
        linha = linha.split("#", 1)[0].strip()
        if not linha:
            continue
        partes = linha.split(None, 1)
        op = partes[0].lower()
        if op not in LAT:
            raise ErroPrograma(f"linha {n}: instrução desconhecida '{partes[0]}'; "
                               f"use {', '.join(LAT)}")
        args = [a.strip() for a in partes[1].split(",")] if len(partes) > 1 else []
        if op == "fld":
            if len(args) != 2:
                raise ErroPrograma(f"linha {n}: fld precisa de 2 operandos: fld fN, desl(xM)")
            m = _MEM.match(args[1].replace(" ", ""))
            if not _FREG.match(args[0]):
                raise ErroPrograma(f"linha {n}: '{args[0]}' não é um registrador f0..f31")
            if not m or not _XREG.match(m.group(2)):
                raise ErroPrograma(f"linha {n}: '{args[1]}' não é um endereço desl(xM), "
                                   f"por exemplo 32(x2)")
            prog.append(f"fld {args[0]},{m.group(1)}({m.group(2)})")
        else:
            if len(args) != 3:
                raise ErroPrograma(f"linha {n}: {op} precisa de 3 registradores (rd, rs1, rs2)")
            for a in args:
                if not _FREG.match(a):
                    raise ErroPrograma(f"linha {n}: '{a}' não é um registrador f0..f31")
            prog.append(f"{op} {','.join(args)}")
    if not prog:
        raise ErroPrograma("o programa não tem nenhuma instrução")
    return prog


def le_latencias(opcao):
    """'fmul.d=6,fdiv.d=20' -> cópia de LAT com essas latências trocadas."""
    lat = dict(LAT)
    for item in opcao.split(","):
        if not item.strip():
            continue
        op, _, num = item.partition("=")
        op = op.strip().lower()
        if op not in LAT:
            raise ErroPrograma(f"--lat: instrução desconhecida '{op}'; use {', '.join(LAT)}")
        if not num.strip().isdigit() or not 1 <= int(num) <= 200:
            raise ErroPrograma(f"--lat: a latência de {op} deve ser um inteiro de 1 a 200")
        lat[op] = int(num)
    return lat


def limite_ciclos(ins, lat):
    """Ciclos de sobra para qualquer programa terminar (o pior caso é serial)."""
    return max(2000, sum(lat[j["op"]] + 4 for j in ins) + 50)


def confere_fim(W, lim):
    if any(w is None for w in W):
        raise ErroPrograma(f"o programa não terminou em {lim} ciclos")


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
    lim = limite_ciclos(ins, lat)
    while (any(w is None for w in W)) and c < lim:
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
    confere_fim(W, lim)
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
    lim = limite_ciclos(ins, lat)
    while any(w is None for w in W) and c < lim:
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
    confere_fim(W, lim)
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


def argumentos(argv):
    """[programa.txt] [--lat op=n,...] -> (nome do arquivo ou None, latências)."""
    arq, lat, k = None, dict(LAT), 0
    while k < len(argv):
        a = argv[k]
        if a == "--lat" and k + 1 < len(argv):
            lat = le_latencias(argv[k + 1]); k += 2; continue
        if a.startswith("--lat="):
            lat = le_latencias(a[6:]); k += 1; continue
        if a.startswith("-"):
            raise ErroPrograma(f"opção desconhecida '{a}'")
        if arq is not None:
            raise ErroPrograma("dê um só arquivo de programa")
        arq = a; k += 1
    return arq, lat


def principal(argv):
    arq, lat = argumentos(argv)
    if arq is None:
        programas = [("EXEMPLO", EXEMPLO), ("RENOMEIA", RENOMEIA)]
    else:
        try:
            texto = open(arq, encoding="utf-8").read()
        except OSError as e:
            raise ErroPrograma(f"não consegui ler '{arq}': {e.strerror}")
        nome = arq.rsplit("/", 1)[-1].rsplit(".", 1)[0]
        programas = [(nome, le_programa(texto))]
    if lat != LAT:
        print("latências:", ", ".join(f"{op} {n}" for op, n in lat.items()))
    for nome, prog in programas:
        print("=====", nome, "placar")
        tabela(placar(prog, lat), "placar")
        print("=====", nome, "Tomasulo (+ROB)")
        tabela(tomasulo(prog, lat, rob=True), "tom")
    print()
    print("(Saída só no terminal: este programa não gera planilha. As planilhas do site,")
    print(" uma aba por ciclo, foram geradas a partir dele por planilhas_placar_tomasulo.py.)")


if __name__ == "__main__":
    try:
        principal(sys.argv[1:])
    except ErroPrograma as e:
        sys.exit(f"erro: {e}")
