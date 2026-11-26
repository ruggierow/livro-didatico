#!/usr/bin/env python3
"""Gera as planilhas de apoio à execução manual do cap. 12: uma para o placar
(CDC 6600) e uma para o algoritmo de Tomasulo, com uma aba por ciclo, no mesmo
leiaute da planilha das aulas do autor (Planilha_Tomasulo.xlsx).

Os estados vêm de placar_tomasulo.py (as mesmas convenções e latências do livro).
As células que mudaram desde o ciclo anterior ficam em amarelo.

Requisitos: Python 3, o arquivo placar_tomasulo.py NA MESMA PASTA deste, e o
pacote openpyxl (instale uma vez com:  python3 -m pip install openpyxl).

Uso (no Terminal, na pasta dos dois arquivos):
  python3 planilhas_placar_tomasulo.py          grava as planilhas nesta pasta
  python3 planilhas_placar_tomasulo.py PASTA    grava as planilhas em PASTA
Saída: Placar_CDC6600_exemplo.xlsx e Tomasulo_exemplo.xlsx. Para outro programa
ou outras latências, edite EXEMPLO e LAT em placar_tomasulo.py e rode de novo.
"""
import sys
from pathlib import Path
try:
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
except ImportError:
    sys.exit("Falta o pacote openpyxl. Instale uma vez com:\n"
             "    python3 -m pip install openpyxl\n"
             "e rode este programa de novo.")

sys.path.insert(0, str(Path(__file__).resolve().parent))
import placar_tomasulo as p

FONTE = "Arial"
F_NORMAL = Font(name=FONTE, size=10)
F_NEGRITO = Font(name=FONTE, size=10, bold=True)
F_TITULO = Font(name=FONTE, size=12, bold=True)
F_MONO = Font(name="Courier New", size=10)
MUDOU = PatternFill("solid", fgColor="FFFF00")
CAB = PatternFill("solid", fgColor="DDE5F0")
FINA = Side(style="thin", color="999999")
CAIXA = Border(left=FINA, right=FINA, top=FINA, bottom=FINA)
CENTRO = Alignment(horizontal="center", vertical="center")
REGS = ["f0", "f2", "f4", "f6", "f8", "f10", "f12", "...", "f30"]
LAT_TXT = ("Latências de execução: fld 2 ciclos; fadd.d/fsub.d 2; fmul.d 10; "
           "fdiv.d 40. A escrita do resultado ocupa mais 1 ciclo.")


def operandos(j):
    if j["op"] == "fld":
        return j["d"], j["end"][0] + "+", j["end"][1]
    return j["d"], j["s"][0], j["s"][1]


def v(x, c):
    return x if x is not None and x <= c else None


def escreve(ws, ref, valor, fonte=F_NORMAL, caixa=True, fundo=None, centro=True):
    cel = ws[ref]
    cel.value = valor
    cel.font = fonte
    if caixa:
        cel.border = CAIXA
    if fundo:
        cel.fill = fundo
    if centro:
        cel.alignment = CENTRO
    return cel


def larguras(ws, w):
    for col, x in w.items():
        ws.column_dimensions[col].width = x


# ------------------------------------------------------------------ placar
def aba_placar(wb, res, c, ant):
    """Aba do ciclo c; ant = dicionário {célula: valor} da aba anterior."""
    ws = wb.create_sheet(f"Ciclo {c}")
    vals = {}

    def put(ref, valor, fonte=F_NORMAL, caixa=True):
        vals[ref] = valor
        muda = c > 0 and ant.get(ref) != valor
        escreve(ws, ref, valor, fonte, caixa, MUDOU if muda else None)

    escreve(ws, "A1", "Situação das instruções:", F_NEGRITO, False, centro=False)
    for col, t in zip("FGHI", ["Emissão", "Leitura dos operandos", "Execução completa",
                               "Escreve resultado"]):
        escreve(ws, f"{col}1", t, F_NEGRITO, fundo=CAB).alignment = Alignment(
            horizontal="center", vertical="center", wrap_text=True)
    for col, t in zip("ABCDE", ["Instrução", "Oper", "rd", "imm/rs1", "rs1/rs2"]):
        escreve(ws, f"{col}2", t, F_NEGRITO, fundo=CAB)
    e = res["estados"].get(c)
    for k, j in enumerate(res["ins"]):
        lin = 3 + k
        escreve(ws, f"A{lin}", k + 1)
        escreve(ws, f"B{lin}", j["op"], F_MONO)
        for col, x in zip("CDE", operandos(j)):
            escreve(ws, f"{col}{lin}", x, F_MONO)
        for col, chave in zip("FGHI", "IRXW"):
            put(f"{col}{lin}", v(e[chave][k], c) if e else None)
    escreve(ws, "A10", "Situação das unidades funcionais:", F_NEGRITO, False, centro=False)
    for col, t in zip("BCDEFGHIJKL", ["Tempo", "Unidade", "Ocupada", "Op", "Fi", "Fj", "Fk",
                                       "Qj", "Qk", "Rj", "Rk"]):
        escreve(ws, f"{col}11", t, F_NEGRITO, fundo=CAB)
    if e:
        linhas, regs = p.retrato_placar(res, c)
    else:
        linhas = [(u, "não", "", "", "", "", "", "", "", "", "") for u in p.UF_PLACAR]
        regs = {}
    for r, (u, b, op, fi, fj, fk, qj, qk, rj, rk, tempo) in enumerate(linhas):
        lin = 12 + r
        escreve(ws, f"C{lin}", u, F_NEGRITO)
        put(f"B{lin}", int(tempo) if tempo else None)
        for col, x in zip("DEFGHIJKL", ["Sim" if b == "sim" else "Não", op, fi, fj, fk, qj, qk,
                                         rj.capitalize() if rj else None,
                                         rk.capitalize() if rk else None]):
            put(f"{col}{lin}", x or None, F_MONO if col in "EFGH" else F_NORMAL)
    escreve(ws, "A18", "Situação dos registradores (unidade que vai escrever):", F_NEGRITO,
            False, centro=False)
    escreve(ws, "B19", "Relógio:", F_NEGRITO, fundo=CAB)
    escreve(ws, "B20", c, F_TITULO)
    for i, r in enumerate(REGS):
        col = "DEFGHIJKL"[i]
        escreve(ws, f"{col}19", r, F_MONO, fundo=CAB)
        put(f"{col}20", regs.get(r) or None)
    escreve(ws, "A22", LAT_TXT, F_NORMAL, False, centro=False)
    escreve(ws, "A23", "Em amarelo: o que mudou em relação ao ciclo anterior. "
            "Tempo = ciclos de execução que ainda faltam.", F_NORMAL, False, centro=False)
    larguras(ws, dict(A=10, B=9, C=10, D=10, E=9, F=11, G=11, H=11, I=11, J=9, K=9, L=9))
    ws.row_dimensions[1].height = 28
    return vals


# ---------------------------------------------------------------- Tomasulo
def aba_tomasulo(wb, res, c, ant):
    ws = wb.create_sheet(f"Ciclo {c}")
    vals = {}

    def put(ref, valor, fonte=F_NORMAL, caixa=True):
        vals[ref] = valor
        muda = c > 0 and ant.get(ref) != valor
        escreve(ws, ref, valor, fonte, caixa, MUDOU if muda else None)

    escreve(ws, "A1", "Situação da instrução:", F_NEGRITO, False, centro=False)
    for col, t in zip("FGH", ["Emissão", "Execução completa", "Escreve resultado"]):
        escreve(ws, f"{col}1", t, F_NEGRITO, fundo=CAB).alignment = Alignment(
            horizontal="center", vertical="center", wrap_text=True)
    for col, t in zip("ABCDE", ["Instrução", "Oper", "rd", "imm/rs1", "rs1/rs2"]):
        escreve(ws, f"{col}2", t, F_NEGRITO, fundo=CAB)
    for col, t in zip("JKLM", ["Nome", "Ocupado", "Endereço", "Tempo"]):
        escreve(ws, f"{col}2", t, F_NEGRITO, fundo=CAB)
    e = res["estados"].get(c)
    if e:
        linhas, regs = p.retrato_tomasulo(res, c)
    else:
        linhas = [(n, "não", "", "", "", "", "", "", "") for n in
                  ["Load1", "Load2", "Load3", "Add1", "Add2", "Add3", "Mult1", "Mult2"]]
        regs = {}
    for k, j in enumerate(res["ins"]):
        lin = 3 + k
        escreve(ws, f"A{lin}", k + 1)
        escreve(ws, f"B{lin}", j["op"], F_MONO)
        for col, x in zip("CDE", operandos(j)):
            escreve(ws, f"{col}{lin}", x, F_MONO)
        for col, chave in zip("FGH", "IXW"):
            put(f"{col}{lin}", v(e[chave][k], c) if e else None)
    for r, linha in enumerate(linhas[:3]):        # buffers de load
        n, b, _op, _vj, _vk, _qj, _qk, end, tempo = linha
        lin = 3 + r
        escreve(ws, f"J{lin}", n, F_NEGRITO)
        put(f"K{lin}", "Sim" if b == "sim" else "Não")
        put(f"L{lin}", end or None, F_MONO)
        put(f"M{lin}", int(tempo) if tempo else None)
    escreve(ws, "A10", "Estações de reserva (RS):", F_NEGRITO, False, centro=False)
    for col, t in zip("CDEFGHIJ", ["Tempo", "Nome", "Ocupada", "Op", "Vj", "Vk", "Qj", "Qk"]):
        escreve(ws, f"{col}11", t, F_NEGRITO, fundo=CAB)
    for r, linha in enumerate(linhas[3:]):
        n, b, op, vj, vk, qj, qk, _end, tempo = linha
        lin = 12 + r
        escreve(ws, f"D{lin}", n, F_NEGRITO)
        put(f"C{lin}", int(tempo) if tempo else None)
        for col, x in zip("EFGHIJ", ["Sim" if b == "sim" else "Não", op, vj, vk, qj, qk]):
            put(f"{col}{lin}", x or None, F_MONO if col in "FGH" else F_NORMAL)
    escreve(ws, "A18", "Estado dos registradores (Qi: estação que vai produzir o valor):",
            F_NEGRITO, False, centro=False)
    escreve(ws, "B19", "Relógio:", F_NEGRITO, fundo=CAB)
    escreve(ws, "B20", c, F_TITULO)
    escreve(ws, "E20", "Qi", F_NEGRITO)
    for i, r in enumerate(REGS):
        col = "FGHIJKLMN"[i]
        escreve(ws, f"{col}19", r, F_MONO, fundo=CAB)
        put(f"{col}20", regs.get(r) or None)
    escreve(ws, "A22", LAT_TXT, F_NORMAL, False, centro=False)
    escreve(ws, "A23", "Valores: R(fN) = lido do banco de registradores na emissão; "
            "vK = resultado da instrução K, capturado no CDB.", F_NORMAL, False, centro=False)
    escreve(ws, "A24", "Em amarelo: o que mudou em relação ao ciclo anterior. "
            "Tempo = ciclos de execução que ainda faltam.", F_NORMAL, False, centro=False)
    larguras(ws, dict(A=10, B=9, C=8, D=10, E=9, F=11, G=11, H=11, I=9, J=9, K=9, L=10,
                      M=8, N=8))
    ws.row_dimensions[1].height = 28
    return vals


SEPARA = PatternFill("solid", fgColor="EAF1F8")     # linha vazia entre blocos
COMENT = Font(name="Courier New", size=10, color="2E7D32")
LAT_TAB = [("fld", "load de ponto flutuante", 2), ("fadd.d", "soma", 2),
           ("fsub.d", "subtração", 2), ("fmul.d", "multiplicação", 10),
           ("fdiv.d", "divisão", 40)]
COMENTARIOS = {"fld f6,32(x2)": "f6  = Mem[x2+32]", "fld f2,40(x3)": "f2  = Mem[x3+40]",
               "fmul.d f0,f2,f4": "f0  = f2 × f4", "fsub.d f8,f6,f2": "f8  = f6 − f2",
               "fdiv.d f10,f0,f6": "f10 = f0 / f6", "fadd.d f6,f8,f2": "f6  = f8 + f2"}


def leia_me(wb, titulo, blocos):
    """blocos: lista de ('texto', [linhas]) | ('programa', None) | ('latencias', None).
    Entre dois blocos, uma linha vazia de cor suave."""
    ws = wb.active
    ws.title = "Leia-me"
    larguras(ws, dict(A=6, B=10, C=16, D=26, E=60))
    escreve(ws, "A1", titulo, F_TITULO, False, centro=False)
    lin = 2

    def separador():
        nonlocal lin
        for col in "ABCDE":
            ws[f"{col}{lin}"].fill = SEPARA
        ws.row_dimensions[lin].height = 8
        lin += 1

    separador()
    for tipo, conteudo in blocos:
        if tipo == "texto":
            for t in conteudo:
                escreve(ws, f"A{lin}", t, F_NORMAL, False, centro=False)
                lin += 1
        elif tipo == "programa":
            escreve(ws, f"A{lin}", "Programa", F_NEGRITO, False, centro=False); lin += 1
            for col, t in zip("ABCD", ["Linha", "Instrução", "Operandos", "Comentário"]):
                escreve(ws, f"{col}{lin}", t, F_NEGRITO, fundo=CAB)
            lin += 1
            for k, txt in enumerate(p.EXEMPLO):
                op, ops = txt.split(None, 1)
                escreve(ws, f"A{lin}", k + 1)
                escreve(ws, f"B{lin}", op, F_MONO, centro=False)
                escreve(ws, f"C{lin}", ops.replace(",", ", "), F_MONO, centro=False)
                escreve(ws, f"D{lin}", "# " + COMENTARIOS.get(txt, ""), COMENT, centro=False)
                lin += 1
        elif tipo == "latencias":
            escreve(ws, f"A{lin}", "Latências de execução", F_NEGRITO, False, centro=False)
            lin += 1
            for col, t in zip("BCD", ["Instrução", "Operação", "Ciclos de execução"]):
                escreve(ws, f"{col}{lin}", t, F_NEGRITO, fundo=CAB)
            lin += 1
            for op, nome, n in LAT_TAB:
                escreve(ws, f"B{lin}", op, F_MONO, centro=False)
                escreve(ws, f"C{lin}", nome, centro=False)
                escreve(ws, f"D{lin}", n)
                lin += 1
            escreve(ws, f"B{lin}", "A escrita do resultado ocupa mais 1 ciclo.", F_NORMAL,
                    False, centro=False)
            lin += 1
        separador()


def gera(saida: Path):
    saida.mkdir(parents=True, exist_ok=True)
    uso = ("texto", [
        "Cada aba \"Ciclo N\" mostra o estado das tabelas no FIM do ciclo N.",
        "A aba \"Ciclo 0\" é o modelo vazio: copie-a para resolver os exercícios à mão.",
        "Em amarelo: as células que mudaram em relação à aba anterior.",
        "Tempo: ciclos de execução que ainda faltam."])
    origem = ("texto", [
        "Gerado por ferramentas/planilhas_placar_tomasulo.py a partir do simulador didático",
        "ferramentas/placar_tomasulo.py, com as convenções do capítulo 12 do livro."])
    # placar
    s = p.placar(p.EXEMPLO)
    wb = Workbook()
    leia_me(wb, "Placar do CDC 6600 — execução manual do exemplo do capítulo 12", [
        ("programa", None), ("latencias", None),
        ("texto", ["Máquina: unidades Integer (loads), Mult1, Mult2, Add (soma e subtração) "
                   "e Divide."]),
        ("texto", ["Etapas: emissão em ordem (para se a unidade está ocupada ou há WAW);",
                   "leitura dos operandos (quando não há RAW pendente); execução;",
                   "escrita do resultado (espera enquanto houver WAR)."]),
        ("texto", ["Um evento num ciclo só é visto pelas outras etapas no ciclo seguinte.",
                   "Uma unidade liberada pela escrita no ciclo c recebe nova instrução no "
                   "ciclo c+1."]),
        ("texto", [f"Resultado: o programa termina no ciclo {s['total']}."]),
        uso, origem])
    ant = {}
    for c in range(0, s["total"] + 1):
        ant = aba_placar(wb, s, c, ant)
    wb.save(saida / "Placar_CDC6600_exemplo.xlsx")
    # Tomasulo
    t = p.tomasulo(p.EXEMPLO)
    wb = Workbook()
    leia_me(wb, "Algoritmo de Tomasulo — execução manual do exemplo do capítulo 12", [
        ("programa", None), ("latencias", None),
        ("texto", ["Máquina: buffers Load1-Load3; estações Add1-Add3 (soma e subtração) e",
                   "Mult1-Mult2 (multiplicação e divisão); um único CDB, com prioridade à",
                   "instrução mais antiga."]),
        ("texto", ["A execução começa no ciclo seguinte ao da chegada do último operando.",
                   "A emissão captura um valor que passa pelo CDB no mesmo ciclo."]),
        ("texto", ["Valores nas estações: R(fN) = lido do banco de registradores na emissão;",
                   "vK = resultado da instrução K, capturado no CDB."]),
        ("texto", [f"Resultado: o programa termina no ciclo {t['total']} (como nos slides "
                   "das aulas)."]),
        uso, origem])
    ant = {}
    for c in range(0, t["total"] + 1):
        ant = aba_tomasulo(wb, t, c, ant)
    wb.save(saida / "Tomasulo_exemplo.xlsx")
    for nome in ("Placar_CDC6600_exemplo.xlsx", "Tomasulo_exemplo.xlsx"):
        print("gravado:", (saida / nome).resolve())


if __name__ == "__main__":
    gera(Path(sys.argv[1]) if len(sys.argv) > 1 else Path("."))
