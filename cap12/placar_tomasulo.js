// =====================================================================
//  placar_tomasulo.js - the chapter 12 teaching simulator (CDC 6600
//  scoreboard and Tomasulo's algorithm) for the browser.
//
//  A line-by-line translation of ../placar_tomasulo.py, which stays the
//  reference: teste_web.py + teste_web.js check that both give the same
//  cycles and the same tables, cycle by cycle, for the book's examples and
//  300 random programs.  Keep the two in step: change the Python first,
//  then this file, then run the tests.
//
//  Works in the browser (global PlacarTomasulo) and in Node (require).
// =====================================================================
(function (raiz) {
"use strict";

const LAT = { "fld": 2, "fadd.d": 2, "fsub.d": 2, "fmul.d": 10, "fdiv.d": 40 };
const OPS = Object.keys(LAT);

class ErroPrograma extends Error {}

const FREG = /^f([0-9]|[12][0-9]|3[01])$/;
const XREG = /^x([0-9]|[12][0-9]|3[01])$/;
const MEM = /^(-?\d+)\((\w+)\)$/;
const ESPACOS = /\s+/;

// Python's str.split(None, 1): split at the first run of whitespace
function separaOp(linha) {
    const m = ESPACOS.exec(linha);
    if (!m) return [linha];
    return [linha.slice(0, m.index), linha.slice(m.index + m[0].length)];
}

function lePrograma(texto) {
    const prog = [];
    const linhas = texto.split(/\r\n|\r|\n/);
    for (let n = 1; n <= linhas.length; n++) {
        const linha = linhas[n - 1].split("#")[0].trim();
        if (!linha) continue;
        const partes = separaOp(linha);
        const op = partes[0].toLowerCase();
        if (!(op in LAT))
            throw new ErroPrograma(`linha ${n}: instrução desconhecida '${partes[0]}'; use ${OPS.join(", ")}`);
        const args = partes.length > 1 && partes[1] !== "" ? partes[1].split(",").map((a) => a.trim()) : [];
        if (op === "fld") {
            if (args.length !== 2)
                throw new ErroPrograma(`linha ${n}: fld precisa de 2 operandos: fld fN, desl(xM)`);
            const m = MEM.exec(args[1].split(" ").join(""));
            if (!FREG.test(args[0]))
                throw new ErroPrograma(`linha ${n}: '${args[0]}' não é um registrador f0..f31`);
            if (!m || !XREG.test(m[2]))
                throw new ErroPrograma(`linha ${n}: '${args[1]}' não é um endereço desl(xM), por exemplo 32(x2)`);
            prog.push(`fld ${args[0]},${m[1]}(${m[2]})`);
        } else {
            if (args.length !== 3)
                throw new ErroPrograma(`linha ${n}: ${op} precisa de 3 registradores (rd, rs1, rs2)`);
            for (const a of args)
                if (!FREG.test(a)) throw new ErroPrograma(`linha ${n}: '${a}' não é um registrador f0..f31`);
            prog.push(`${op} ${args.join(",")}`);
        }
    }
    if (!prog.length) throw new ErroPrograma("o programa não tem nenhuma instrução");
    return prog;
}

function leLatencias(opcao) {
    const lat = Object.assign({}, LAT);
    for (const item of opcao.split(",")) {
        if (!item.trim()) continue;
        const k = item.indexOf("=");
        const op = (k < 0 ? item : item.slice(0, k)).trim().toLowerCase();
        const num = k < 0 ? "" : item.slice(k + 1).trim();
        if (!(op in LAT)) throw new ErroPrograma(`--lat: instrução desconhecida '${op}'; use ${OPS.join(", ")}`);
        if (!/^\d+$/.test(num) || +num < 1 || +num > 200)
            throw new ErroPrograma(`--lat: a latência de ${op} deve ser um inteiro de 1 a 200`);
        lat[op] = +num;
    }
    return lat;
}

function limiteCiclos(ins, lat) {
    let soma = 0;
    for (const j of ins) soma += lat[j.op] + 4;
    return Math.max(2000, soma + 50);
}

function confereFim(W, lim) {
    if (W.some((w) => w === null)) throw new ErroPrograma(`o programa não terminou em ${lim} ciclos`);
}

function decodifica(txt) {
    const [op, resto] = separaOp(txt);
    const args = resto.split(",").map((a) => a.trim());
    if (op === "fld") {
        const m = /^(-?\d+)\((x\d+)\)/.exec(args[1]);
        return { op, d: args[0], s: [], end: [m[1], m[2]], txt };
    }
    return { op, d: args[0], s: args.slice(1, 3), txt };
}

const nulos = (n) => new Array(n).fill(null);
const maximo = (v) => v.reduce((a, b) => (b > a ? b : a), -Infinity);

// ---------------------------------------------------------------- placar
const UF_PLACAR = ["Integer", "Mult1", "Mult2", "Add", "Divide"];

function classePlacar(op) {
    return { "fld": ["Integer"], "fadd.d": ["Add"], "fsub.d": ["Add"],
             "fmul.d": ["Mult1", "Mult2"], "fdiv.d": ["Divide"] }[op];
}

function placar(programa, lat = LAT) {
    const ins = programa.map(decodifica);
    const n = ins.length;
    const I = nulos(n), R = nulos(n), X = nulos(n), W = nulos(n);
    const ufDe = nulos(n);
    const prod = ins.map(() => new Map());          // fonte -> índice do produtor (na emissão)
    let prox = 0, c = 0;
    const estados = {};
    const lim = limiteCiclos(ins, lat);
    const get = (m, k) => (m.has(k) ? m.get(k) : null);
    while (W.some((w) => w === null) && c < lim) {
        c += 1;
        const ocupada = (u) => {
            for (let i = 0; i < n; i++)
                if (ufDe[i] === u && I[i] !== null && I[i] < c && (W[i] === null || W[i] >= c)) return true;
            return false;
        };
        const ativaEscreve = (reg) => {
            for (let i = 0; i < n; i++)
                if (I[i] !== null && I[i] < c && (W[i] === null || W[i] >= c) && ins[i].d === reg) return true;
            return false;
        };
        // escrita
        for (let i = 0; i < n; i++) {
            if (W[i] === null && X[i] !== null && X[i] < c) {
                const d = ins[i].d;
                let war = false;
                for (let k = 0; k < n && !war; k++) {
                    const pk = get(prod[k], d);
                    war = I[k] !== null && I[k] < c && k !== i &&
                          (R[k] === null || R[k] >= c) && ins[k].s.includes(d) &&
                          pk !== i &&
                          (pk === null || (W[pk] !== null && W[pk] < c));
                }
                if (!war) W[i] = c;
            }
        }
        // execução (término)
        for (let i = 0; i < n; i++)
            if (X[i] === null && R[i] !== null && R[i] + lat[ins[i].op] === c) X[i] = c;
        // leitura dos operandos
        for (let i = 0; i < n; i++) {
            if (R[i] === null && I[i] !== null && I[i] < c) {
                let pronto = true;
                for (const p of prod[i].values())
                    if (!(p === null || (W[p] !== null && W[p] < c))) { pronto = false; break; }
                if (pronto) R[i] = c;
            }
        }
        // emissão
        if (prox < n) {
            const j = ins[prox];
            const livres = classePlacar(j.op).filter((u) => !ocupada(u));
            if (livres.length && !ativaEscreve(j.d)) {
                I[prox] = c;
                ufDe[prox] = livres[0];
                for (const s of j.s) {
                    let ult = null;
                    for (let i = 0; i < prox; i++)
                        if (ins[i].d === s && (W[i] === null || W[i] >= c)) ult = i;
                    prod[prox].set(s, ult);
                }
                prox += 1;
            }
        }
        estados[c] = { I: I.slice(), R: R.slice(), X: X.slice(), W: W.slice() };
    }
    confereFim(W, lim);
    return { ins, I, R, X, W, uf: ufDe, prod, estados, total: maximo(W) };
}

function retratoPlacar(res, c, lat = LAT) {
    // As três tabelas do placar ao FIM do ciclo c.
    const { ins, uf, prod } = res;
    const e = res.estados[c];
    const { I, R, X, W } = e;
    const n = ins.length;
    const ativa = (i) => I[i] !== null && I[i] <= c && (W[i] === null || W[i] > c);
    const linhasUf = [];
    for (const u of UF_PLACAR) {
        let i = null;
        for (let k = 0; k < n; k++) if (uf[k] === u && ativa(k)) { i = k; break; }
        if (i === null) { linhasUf.push([u, "não", "", "", "", "", "", "", "", "", ""]); continue; }
        const j = ins[i];
        let fj, fk;
        if (j.op !== "fld") { const s2 = j.s.concat(["", ""]); fj = s2[0]; fk = s2[1]; }
        else { fj = ""; fk = j.end[1]; }
        const q = (s) => {
            const p = prod[i].has(s) ? prod[i].get(s) : null;
            return p !== null && (W[p] === null || W[p] > c) ? uf[p] : "";
        };
        const rdy = (s, ehInt = false) => {
            if (ehInt) return R[i] === null || R[i] > c ? "sim" : "não";
            if (R[i] !== null && R[i] <= c) return "não";          // já leu: Rj/Rk voltam a não
            return q(s) ? "não" : "sim";
        };
        const [qj, qk] = j.op !== "fld" ? [q(fj), q(fk)] : ["", ""];
        const rj = fj ? rdy(fj) : "";
        const rk = rdy(fk, j.op === "fld");
        let tempo = "";
        if (R[i] !== null && R[i] <= c && (X[i] === null || X[i] >= c)) tempo = String(R[i] + lat[j.op] - c);
        linhasUf.push([u, "sim", j.op, j.d, fj, fk, qj, qk, rj, rk, tempo]);
    }
    const regs = {};
    for (let i = 0; i < n; i++) if (ativa(i)) regs[ins[i].d] = uf[i];
    return [linhasUf, regs];
}

// -------------------------------------------------------------- Tomasulo
const ESTACOES = ["Load1", "Load2", "Load3", "Add1", "Add2", "Add3", "Mult1", "Mult2"];

function classeTom(op) {
    return { "fld": ["Load1", "Load2", "Load3"], "fadd.d": ["Add1", "Add2", "Add3"],
             "fsub.d": ["Add1", "Add2", "Add3"], "fmul.d": ["Mult1", "Mult2"],
             "fdiv.d": ["Mult1", "Mult2"] }[op];
}

function tomasulo(programa, lat = LAT, nCdb = 1, rob = false) {
    const ins = programa.map(decodifica);
    const n = ins.length;
    const I = nulos(n), S = nulos(n), X = nulos(n), W = nulos(n);
    const rs = nulos(n);
    const fonte = ins.map(() => new Map());         // reg -> ['V', null] ou ['Q', produtor]
    let prox = 0, c = 0;
    const estados = {};
    const lim = limiteCiclos(ins, lat);
    while (W.some((w) => w === null) && c < lim) {
        c += 1;
        // escrita (CDB): quem terminou antes de c, mais antigos primeiro
        const prontos = [];
        for (let i = 0; i < n; i++) if (W[i] === null && X[i] !== null && X[i] < c) prontos.push(i);
        for (const i of prontos.slice(0, nCdb)) W[i] = c;
        // início/fim de execução
        for (let i = 0; i < n; i++) {
            if (S[i] === null && I[i] !== null && I[i] < c) {
                let pronto = true;
                for (const [t, p] of fonte[i].values())
                    if (!(t === "V" || (W[p] !== null && W[p] < c))) { pronto = false; break; }
                if (pronto) S[i] = c;
            }
            if (S[i] !== null && X[i] === null && S[i] + lat[ins[i].op] - 1 === c) X[i] = c;
        }
        // emissão (vê as escritas deste ciclo)
        if (prox < n) {
            const j = ins[prox];
            const ocup = new Set();
            for (let i = 0; i < n; i++) if (I[i] !== null && (W[i] === null || W[i] >= c)) ocup.add(rs[i]);
            const livres = classeTom(j.op).filter((e) => !ocup.has(e));
            if (livres.length) {
                I[prox] = c;
                rs[prox] = livres[0];
                for (const s of j.s) {
                    let ult = null;
                    for (let i = 0; i < prox; i++) if (ins[i].d === s) ult = i;
                    if (ult !== null && (W[ult] === null || W[ult] > c)) fonte[prox].set(s, ["Q", ult]);
                    else fonte[prox].set(s, ["V", ult]);
                }
                prox += 1;
            }
        }
        estados[c] = { I: I.slice(), S: S.slice(), X: X.slice(), W: W.slice() };
    }
    confereFim(W, lim);
    let C = null;
    if (rob) {
        C = nulos(n);
        let ult = 0;
        for (let i = 0; i < n; i++) { C[i] = Math.max(W[i] + 1, ult + 1); ult = C[i]; }
    }
    return { ins, I, S, X, W, rs, fonte, estados, C, total: rob ? maximo(C) : maximo(W) };
}

function retratoTomasulo(res, c, lat = LAT) {
    // Estações, buffers de load e estado dos registradores ao FIM do ciclo c.
    // Linha: [nome, ocupada, op, Vj, Vk, Qj, Qk, endereço, tempo restante].
    const { ins, rs, fonte } = res;
    const e = res.estados[c];
    const { I, S, X, W } = e;
    const n = ins.length;
    const ativa = (i) => I[i] !== null && I[i] <= c && (W[i] === null || W[i] > c);
    const linhas = [];
    for (const nome of ESTACOES) {
        let i = null;
        for (let k = 0; k < n; k++) if (rs[k] === nome && ativa(k)) { i = k; break; }
        if (i === null) { linhas.push([nome, "não", "", "", "", "", "", "", ""]); continue; }
        const j = ins[i];
        let tempo = "";
        if (S[i] !== null && S[i] <= c && (X[i] === null || X[i] >= c)) tempo = String(S[i] + lat[j.op] - 1 - c);
        if (j.op === "fld") {
            linhas.push([nome, "sim", j.op, "", "", "", "", `${j.end[0]}+${j.end[1]}`, tempo]);
            continue;
        }
        const cols = [];
        for (const s of j.s) {
            const [t, p] = fonte[i].get(s);
            if (t === "V") cols.push([p !== null ? `v${p + 1}` : `R(${s})`, ""]);
            else if (W[p] !== null && W[p] <= c) cols.push([`v${p + 1}`, ""]);
            else cols.push(["", rs[p]]);
        }
        const [[vj, qj], [vk, qk]] = cols;
        linhas.push([nome, "sim", j.op, vj, vk, qj, qk, "", tempo]);
    }
    const regs = {};
    for (let i = 0; i < n; i++) if (ativa(i)) regs[ins[i].d] = rs[i];
    return [linhas, regs];
}

const EXEMPLO = ["fld f6,32(x2)", "fld f2,40(x3)", "fmul.d f0,f2,f4",
                 "fsub.d f8,f6,f2", "fdiv.d f10,f0,f6", "fadd.d f6,f8,f2"];
const RENOMEIA = ["fdiv.d f0,f2,f4", "fadd.d f6,f0,f8", "fmul.d f8,f10,f12", "fld f6,0(x1)"];

const api = { LAT, ErroPrograma, lePrograma, leLatencias, decodifica, placar, retratoPlacar,
              tomasulo, retratoTomasulo, UF_PLACAR, ESTACOES, EXEMPLO, RENOMEIA };
if (typeof module === "object" && module.exports) module.exports = api;
else raiz.PlacarTomasulo = api;
})(typeof window !== "undefined" ? window : globalThis);
