# Placar e Tomasulo com o seu programa — capítulo 15

*English version below.*

Dois programas em Python 3 acompanham o capítulo 15 do livro, "Execução especulativa fora de
ordem" (a pasta continua se chamando `cap12`):

| Arquivo | O que faz |
|---|---|
| `placar_tomasulo.py` | Simula o placar do CDC 6600 e o algoritmo de Tomasulo (com ROB) e imprime, no Terminal, o ciclo de cada etapa de cada instrução |
| `planilhas_placar_tomasulo.py` | Gera duas planilhas Excel, uma do placar e uma do Tomasulo, com uma aba por ciclo e as mudanças em amarelo. Precisa do `placar_tomasulo.py` na mesma pasta |

Sem nada além do nome, os dois rodam os exemplos do livro e dão exatamente as
tabelas e as planilhas do capítulo 15. Com um arquivo de texto, rodam o **seu**
programa.

## 1. Instalar

- Python 3 (no Mac já vem instalado; no Windows, baixe em python.org).
- Para as planilhas, o pacote openpyxl, uma vez só:
  ```
  python3 -m pip install openpyxl
  ```
- Ponha os dois `.py` na mesma pasta e abra o Terminal nessa pasta.

## 2. Escrever o programa

Um arquivo de texto (por exemplo, `meu_programa.txt`), uma instrução por linha:

```
# y = a·x + y para um elemento (f0 = a)
fld    f2, 0(x1)       # x[0]
fld    f4, 0(x2)       # y[0]
fmul.d f6, f0, f2      # a·x[0]
fadd.d f8, f6, f4      # a·x[0] + y[0]
```

- **Instruções:** `fld`, `fadd.d`, `fsub.d`, `fmul.d`, `fdiv.d`, as do capítulo 15.
- **Registradores:** de `f0` a `f31`. No `fld`, o endereço é `deslocamento(xN)`, com `x0` a `x31`.
- **Comentários:** começam com `#`, numa linha só deles ou no fim de uma instrução.
- **Espaços, tabulações e maiúsculas:** livres.

Há dois exemplos prontos nesta pasta do site: `exemplo_livro.txt`, o programa do
capítulo, e `exemplo_longo.txt`, com 10 instruções.

## 3. Rodar

Ver os ciclos no Terminal:
```
python3 placar_tomasulo.py meu_programa.txt
```

Gerar as planilhas `Placar_meu_programa.xlsx` e `Tomasulo_meu_programa.xlsx`:
```
python3 planilhas_placar_tomasulo.py meu_programa.txt
```

Opções, nos dois programas:

| Opção | Efeito |
|---|---|
| `--lat fmul.d=6,fdiv.d=20` | muda as latências citadas; as outras ficam com as do livro (fld 3, fadd.d 3, fsub.d 3, fmul.d 6, fdiv.d 20) |
| `--saida PASTA` | (só nas planilhas) grava as planilhas em PASTA |

Erros no programa aparecem com o número da linha, por exemplo:
```
erro: linha 3: fadd.d precisa de 3 registradores (rd, rs1, rs2)
```

## 4. A máquina simulada

São as convenções do capítulo 15, iguais nos exemplos do livro e no seu programa:

- **Emissão:** uma instrução por ciclo, em ordem.
- **Placar:** unidades Integer (loads), Mult1, Mult2, Add (soma e subtração) e Divide.
- **Tomasulo:**
  - buffers de load Load1 a Load3;
  - estações Add1 a Add3 (soma e subtração) e Mult1 e Mult2 (multiplicação e divisão);
  - um único CDB, com prioridade à instrução mais antiga;
  - com ROB, a efetivação é em ordem, uma por ciclo.
- **Visibilidade:** um evento num ciclo só é visto pelas outras etapas no ciclo seguinte. A exceção é a emissão do Tomasulo, que captura um valor que passa pelo CDB no mesmo ciclo.

Nas planilhas, a aba "Ciclo 0" é o modelo vazio para resolver à mão. A
planilha do Tomasulo não tem ROB, como no livro. Por isso ela termina antes
do total que o Terminal mostra com ROB: no exemplo do livro, 38 contra 40.

## 5. No navegador, sem instalar nada

A página [`placar_tomasulo.html`](placar_tomasulo.html), nesta mesma pasta do
site, faz o mesmo no navegador. Você escreve o programa, escolhe as latências e
vê o resumo e as tabelas de cada ciclo, com as mudanças em amarelo. Para usá-la
sem internet, baixe `placar_tomasulo.html` e `placar_tomasulo.js` para a mesma
pasta e abra o `.html`. A página dá os mesmos resultados do Python, mas não
grava as planilhas `.xlsx`.

---

# Scoreboard and Tomasulo with your own program — chapter 15

Two Python 3 programs come with chapter 15 of the book, "Speculative out-of-order execution" (the folder is still called `cap12`):

| File | What it does |
|---|---|
| `placar_tomasulo.py` | Simulates the CDC 6600 scoreboard and Tomasulo's algorithm (with a ROB) and prints, in the Terminal, the cycle of each step of each instruction |
| `planilhas_placar_tomasulo.py` | Generates two Excel spreadsheets, one for the scoreboard and one for Tomasulo, with one tab per cycle and the changes in yellow. It needs `placar_tomasulo.py` in the same folder |

With no arguments, both run the book's examples and give exactly the tables and
spreadsheets of chapter 15. Given a text file, they run **your** program. The
programs' messages and the spreadsheets are in Portuguese.

## 1. Install

- Python 3 (already installed on a Mac; on Windows, download it from python.org).
- For the spreadsheets, the openpyxl package, once:
  ```
  python3 -m pip install openpyxl
  ```
- Put both `.py` files in the same folder and open the Terminal in that folder.

## 2. Write the program

A text file (for example, `my_program.txt`), one instruction per line:

```
# y = a·x + y for one element (f0 = a)
fld    f2, 0(x1)       # x[0]
fld    f4, 0(x2)       # y[0]
fmul.d f6, f0, f2      # a·x[0]
fadd.d f8, f6, f4      # a·x[0] + y[0]
```

- **Instructions:** `fld`, `fadd.d`, `fsub.d`, `fmul.d`, `fdiv.d`, those of chapter 15.
- **Registers:** `f0` to `f31`. In `fld`, the address is `offset(xN)`, with `x0` to `x31`.
- **Comments:** start with `#`, on a line of their own or after an instruction.
- **Spaces, tabs and capitals:** free.

Two ready-made examples are in this folder of the site: `exemplo_livro.txt`, the chapter's
program, and `exemplo_longo.txt`, with 10 instructions.

## 3. Run

See the cycles in the Terminal:
```
python3 placar_tomasulo.py my_program.txt
```

Generate the spreadsheets `Placar_my_program.xlsx` and `Tomasulo_my_program.xlsx`:
```
python3 planilhas_placar_tomasulo.py my_program.txt
```

Options, in both programs:

| Option | Effect |
|---|---|
| `--lat fmul.d=6,fdiv.d=20` | changes the latencies given; the others keep the book's values (fld 3, fadd.d 3, fsub.d 3, fmul.d 6, fdiv.d 20) |
| `--saida FOLDER` | (spreadsheets only) writes the spreadsheets into FOLDER |

Errors in the program show the line number, for example:
```
erro: linha 3: fadd.d precisa de 3 registradores (rd, rs1, rs2)
```
(line 3: fadd.d needs 3 registers).

## 4. The simulated machine

These are the conventions of chapter 15, the same for the book's examples and
for your program:

- **Issue:** one instruction per cycle, in order.
- **Scoreboard:** units Integer (loads), Mult1, Mult2, Add (add and subtract) and Divide.
- **Tomasulo:**
  - load buffers Load1 to Load3;
  - stations Add1 to Add3 (add and subtract) and Mult1 and Mult2 (multiply and divide);
  - a single CDB, with priority to the oldest instruction;
  - with a ROB, commit is in order, one per cycle.
- **Visibility:** an event in one cycle is seen by the other steps only in the next cycle. The exception is Tomasulo's issue, which captures a value going through the CDB in the same cycle.

In the spreadsheets, the "Ciclo 0" tab is the blank template for working by
hand. The Tomasulo spreadsheet has no ROB, as in the book. That is why it ends
before the total the Terminal shows with a ROB: 38 against 40 in the book's
example.

## 5. In the browser, with nothing to install

The page [`placar_tomasulo.html`](placar_tomasulo.html), in this same folder of
the site, does the same in the browser. You write the program, choose the
latencies and see the summary and the tables of each cycle, with the changes in
yellow. To use it offline, download `placar_tomasulo.html` and
`placar_tomasulo.js` into the same folder and open the `.html`. The page gives
the same results as the Python, but it does not write the `.xlsx` spreadsheets.
