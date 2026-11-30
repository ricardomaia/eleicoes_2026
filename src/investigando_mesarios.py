"""Conferência da aba Investigando: números de título de mesário repetidos em seções diferentes
(relatório da Arvor, brasil.arvor.co/auditoria_urnas_2026.html, 23/11/2026).

O que o script faz, a partir dos logs de urna publicados pelo TSE (arquivo log.jez de cada seção,
um ZIP com o logd.dat e, quando houve troca de urna, o log da urna anterior em outro .jez dentro dele):

  baixar    baixa o log.jez de uma lista de seções (turno,uf,municipio,zona,secao), pelo índice aux.json
            do sistema de divulgação (resultados.tse.jus.br), escolhendo o pacote com situação "Totalizado"
  pares     para os 43 pares de seções de municípios diferentes listados pela Arvor (pares_municipios.csv),
            acha nos dois logs o número em comum nas mensagens "Mesário N registrado" e descreve o que o
            número fez em cada lado: registros, "é eleitor da seção", habilitações, presença no outro turno
            e existência de outro mesário no mesmo log com número a até 3 edições de distância
  amostra   numa pasta de logs sorteados, conta mesários distintos por seção, tentativas de registro
            recusadas ("Digitado título inválido para o registro de mesário") e pares de números parecidos
  dv        implementa os dígitos verificadores do título (módulo 11, Res. TSE 23.659/2021, art. 36) e mede,
            com os números reais dos logs, a fração de erros de cada tipo que a urna aceitaria

Uso (venv de ~/dados-tse):
  python src/investigando_mesarios.py baixar <pasta_destino> <lista.txt>
  python src/investigando_mesarios.py pares <pasta_arvor> <pasta_logs> <pasta_logs_outro_turno>
  python src/investigando_mesarios.py amostra <pasta_logs>
  python src/investigando_mesarios.py dv <pasta_logs>

Os resultados usados na aba estão em docs/investigando/arquivo/instagram_DgWQp38x2Bi/evidencias/.
"""
from __future__ import annotations

import collections
import csv
import io
import json
import os
import random
import re
import sys
import time
import urllib.request
import zipfile
from pathlib import Path

RE_REG = re.compile(r"Mes.rio (\d{12}) registrado")
RE_INV = re.compile(r"inv.lido para o registro de mes")
PLEITO = {"1": "3220", "2": "3221"}
DIA = {"1": "04/10/2026", "2": "25/10/2026"}


def linhas(arq: Path) -> list[str]:
    """Todas as linhas do log da seção, inclusive as dos .jez aninhados (urnas anteriores)."""
    out = []
    with zipfile.ZipFile(arq) as z:
        for n in z.namelist():
            b = z.read(n)
            if n.endswith(".jez"):
                with zipfile.ZipFile(io.BytesIO(b)) as z2:
                    for m in z2.namelist():
                        out += z2.read(m).decode("latin-1").splitlines()
            else:
                out += b.decode("latin-1").splitlines()
    return out


def registrados(ll: list[str]) -> set[str]:
    return {m.group(1) for l in ll for m in [RE_REG.search(l)] if m}


def lev(a: str, b: str) -> int:
    d = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        p = d[:]
        d[0] = i
        for j, cb in enumerate(b, 1):
            d[j] = min(p[j] + 1, d[j - 1] + 1, p[j - 1] + (ca != cb))
    return d[-1]


# ---------------------------------------------------------------- baixar
def _get(u: str) -> bytes:
    for t in range(6):
        try:
            req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"})
            return urllib.request.urlopen(req, timeout=60).read()
        except urllib.error.HTTPError as e:
            if e.code == 404:
                raise
            time.sleep(2 * (t + 1))
        except Exception:
            time.sleep(2 * (t + 1))
    raise RuntimeError(u)


def baixar(dest: Path, lista: Path) -> None:
    dest.mkdir(exist_ok=True)
    for l in [x.strip() for x in lista.read_text().splitlines() if x.strip()]:
        turno, uf, mun, zona, sec = l.split(",")
        uf, mun, zona, sec, p = uf.lower(), int(mun), int(zona), int(sec), PLEITO[turno]
        nome = dest / f"t{turno}_{uf}_{mun:05d}_{zona:04d}_{sec:04d}.jez"
        if nome.exists():
            continue
        base = f"https://resultados.tse.jus.br/oficial/ele2026/arquivo-urna/{p}/dados/{uf}/{mun:05d}/{zona:04d}/{sec:04d}"
        aux = json.loads(_get(f"{base}/p00{p}-{uf}-m{mun:05d}-z{zona:04d}-s{sec:04d}-aux.json"))
        hashes = aux.get("hashes", [])
        h = ([x for x in hashes if x.get("st") == "Totalizado"] or hashes)[-1]
        nm = next(a["nm"] for a in h["arq"] if a["nm"].endswith("-log.jez"))
        nome.write_bytes(_get(f"{base}/{h['hash']}/{nm}"))
        with (dest / "indice.txt").open("a") as f:
            f.write(f"{l},{h['hash']},{nm}\n")
        print("ok", nome.name, flush=True)


# ---------------------------------------------------------------- pares
def _chave(pares_secoes, p, lado):
    for r in pares_secoes:
        if (r["turno"] == p["turno"] and r["uf_" + lado].upper() == p["uf_" + lado]
                and r["municipio_" + lado] == p["municipio_" + lado]
                and int(r["zona_" + lado]) == int(p["zona_" + lado]) and int(r["secao_" + lado]) == int(p["secao_" + lado])):
            return r["turno"], r["uf_" + lado].upper(), int(r["mun_" + lado]), int(r["zona_" + lado]), int(r["secao_" + lado])
    raise KeyError(p)


def _lado(num: str, ll: list[str], lo: list[str] | None) -> dict:
    regs = [l.split("\t")[0] for l in ll if RE_REG.search(l) and num in l]
    outros = registrados(ll) - {num}
    res = dict(
        registros=regs,
        eleitor_da_secao=any(num in l and "eleitor da se" in l and " n" not in l.split(num)[1][:3] for l in ll),
        habilitacoes=sum(1 for l in ll if num in l and "habilitou" in l),
        biometria_encontrada=sum(1 for l in ll if num in l and "encontrada" in l),
        parecidos_mesmo_log=sorted((o, lev(num, o)) for o in outros if lev(num, o) <= 3),
        invalidos_registro_mesario=sum(1 for l in ll if RE_INV.search(l)),
        n_mesarios=len(outros) + 1,
    )
    if lo is not None:
        ro = registrados(lo)
        res["presente_outro_turno"] = num in ro
        res["parecidos_outro_turno"] = sorted((o, lev(num, o)) for o in ro if o != num and lev(num, o) <= 3)
    return res


def pares(arvor: Path, logs: Path, logs_outro: Path) -> None:
    lista = list(csv.DictReader(open(arvor / "mesarios_pares_municipios.csv", newline="", encoding="utf-8")))
    ps = list(csv.DictReader(open(arvor / "mesarios_pares_de_secoes.csv", newline="", encoding="utf-8")))
    saida = []
    for p in lista:
        lados = {}
        for lado in "ab":
            t, uf, mun, zona, sec = _chave(ps, p, lado)
            ll = linhas(logs / f"par_t{t}_{uf}_{mun:05d}_{zona:04d}_{sec:04d}.jez")
            fo = logs_outro / f"t{'2' if t == '1' else '1'}_{uf.lower()}_{mun:05d}_{zona:04d}_{sec:04d}.jez"
            lados[lado] = (ll, linhas(fo) if fo.exists() else None)
        comum = registrados(lados["a"][0]) & registrados(lados["b"][0])
        for num in sorted(comum):
            saida.append(dict(turno=p["turno"], km=p["km"], num=num,
                              a=f"{p['uf_a']} {p['municipio_a']} z{p['zona_a']} s{p['secao_a']}",
                              b=f"{p['uf_b']} {p['municipio_b']} z{p['zona_b']} s{p['secao_b']}",
                              A=_lado(num, *lados["a"]), B=_lado(num, *lados["b"])))
    json.dump(saida, open("pares_similares.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for r in saida:
        print(f"\nT{r['turno']} {r['km']} km  {r['num']}")
        for lado in "AB":
            x = r[lado]
            print(f"  {lado} {r[lado.lower()]}: registros={x['registros']} eleitorDaSecao={x['eleitor_da_secao']} "
                  f"habilitacoes={x['habilitacoes']} outroTurno={x.get('presente_outro_turno')} "
                  f"parecidos={x['parecidos_mesmo_log'] or x.get('parecidos_outro_turno')} mesarios={x['n_mesarios']}")


# ---------------------------------------------------------------- amostra
def amostra(pasta: Path) -> None:
    res = []
    for f in sorted(pasta.glob("t*.jez")):
        t = f.name[1]
        ll = [l for l in linhas(f) if l.startswith(DIA[t])]
        nums = sorted(registrados(ll))
        res.append(dict(arq=f.name, turno=t, n_mesarios=len(nums), invalidos=sum(1 for l in ll if RE_INV.search(l)),
                        pares=[(a, b, lev(a, b)) for i, a in enumerate(nums) for b in nums[i + 1:] if lev(a, b) <= 2]))
    json.dump(res, open(f"{pasta.name}_resumo.json", "w"), indent=1)
    for t in "12":
        r = [x for x in res if x["turno"] == t]
        if not r:
            continue
        print(f"T{t}: secoes={len(r)} mesarios distintos por secao={collections.Counter(x['n_mesarios'] for x in r)} "
              f"registros={sum(x['n_mesarios'] for x in r)} tentativas invalidas={sum(x['invalidos'] for x in r)} "
              f"secoes com par parecido={sum(1 for x in r if x['pares'])} {[x['pares'] for x in r if x['pares']]}")


# ---------------------------------------------------------------- dv
def dv_ok(n: str, variante_sp_mg: bool = False) -> bool:
    """Dígitos verificadores do título: 8 dígitos sequenciais × pesos 2..9, resto por 11 (10 vira 0);
    depois UF (2 dígitos) e o 1º verificador × pesos 7, 8, 9. Na variante, resto 0 vira 1 para SP e MG."""
    if len(n) != 12 or not n.isdigit() or not 1 <= int(n[8:10]) <= 28:
        return False
    uf, d1, d2 = n[8:10], int(n[10]), int(n[11])
    r = sum(int(c) * w for c, w in zip(n[:8], range(2, 10))) % 11
    r = 0 if r == 10 else r
    if variante_sp_mg and r == 0 and uf in ("01", "02"):
        r = 1
    if r != d1:
        return False
    r2 = (int(uf[0]) * 7 + int(uf[1]) * 8 + d1 * 9) % 11
    r2 = 0 if r2 == 10 else r2
    if variante_sp_mg and r2 == 0 and uf in ("01", "02"):
        r2 = 1
    return r2 == d2


def dv(pasta: Path, n_sim: int = 200000) -> None:
    nums = sorted({k for f in pasta.glob("t*.jez") for k in registrados(linhas(f))})
    aceita = lambda n: dv_ok(n) or dv_ok(n, True)
    print("números distintos nos logs:", len(nums), "aceitos pelos dígitos verificadores:", sum(map(aceita, nums)))
    random.seed(1)

    def erro(n: str, tipo: str) -> str | None:
        seq = n[:8]
        if tipo == "troca um dígito":
            i = random.randrange(12)
            return n[:i] + random.choice([c for c in "0123456789" if c != n[i]]) + n[i + 1:]
        if tipo == "inverte dois vizinhos":
            i = random.randrange(11)
            return None if n[i] == n[i + 1] else n[:i] + n[i + 1] + n[i] + n[i + 2:]
        if tipo == "zero a mais no início, um dígito a menos":
            i = random.randrange(8)
            return "0" + seq[:i] + seq[i + 1:] + n[8:]
        if tipo == "um dígito a mais e outro a menos":
            i, j, d = random.randrange(8), random.randrange(9), random.choice("0123456789")
            s = seq[:i] + seq[i + 1:]
            m = s[:j] + d + s[j:] + n[8:]
            return None if m == n else m
        raise ValueError(tipo)

    for tipo in ["troca um dígito", "inverte dois vizinhos", "zero a mais no início, um dígito a menos", "um dígito a mais e outro a menos"]:
        acc = tot = 0
        while tot < n_sim:
            m = erro(random.choice(nums), tipo)
            if m is None:
                continue
            tot += 1
            acc += aceita(m)
        print(f"{tipo}: a urna aceitaria {100 * acc / tot:.2f}% dos números errados")


if __name__ == "__main__":
    cmd, args = sys.argv[1], [Path(a) for a in sys.argv[2:]]
    {"baixar": baixar, "pares": pares, "amostra": amostra, "dv": dv}[cmd](*args)
