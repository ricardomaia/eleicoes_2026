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
  votos     para cada log das pastas dadas, conta no dia da eleição as mensagens "Eleitor foi habilitado" e
            "O voto do eleitor foi computado", separadas por número de série da urna (um pacote de contingência
            carrega o log de outra urna), e compara com os aptos e o comparecimento da seção nos dados do TSE
            (secoes_2026.parquet, gerado pelos scripts de análise); grava votos_vs_aptos.csv
  energia   imprime, de um pacote log.jez, as linhas sobre alimentação elétrica, bateria, desligamento e troca
            de urna, com o número de série e a seção de cada urna e a contagem de votos de cada trecho
  zonas     compara, em cada zona eleitoral, a vantagem de um candidato sobre o outro nas seções com número de
            mesário repetido (lista da Arvor) e nas demais seções da zona; grava zonas_diferencas.csv

Uso (venv de ~/dados-tse):
  python src/investigando_mesarios.py baixar <pasta_destino> <lista.txt>
  python src/investigando_mesarios.py pares <pasta_arvor> <pasta_logs> <pasta_logs_outro_turno>
  python src/investigando_mesarios.py amostra <pasta_logs>
  python src/investigando_mesarios.py dv <pasta_logs>
  python src/investigando_mesarios.py votos <pasta_logs> [<pasta_logs> ...]
  python src/investigando_mesarios.py energia <pacote.jez> [<pacote.jez> ...]
  python src/investigando_mesarios.py zonas <pasta_arvor>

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


# ---------------------------------------------------------------- votos
RE_NOME = re.compile(r"t([12])_([a-zA-Z]{2})_(\d+)_(\d+)_(\d+)\.jez$")
RE_SECAO = re.compile(r"Se..o Eleitoral: (\d{4})")
SECOES_PARQUET = Path(os.environ.get("SECOES_PARQUET", Path.home() / "dados-tse" / "interim" / "secoes_2026.parquet"))


def partes(arq: Path) -> list[tuple[str, list[str]]]:
    """Cada arquivo de log do pacote (o logd.dat e os dos .jez aninhados), com as suas linhas."""
    out = []
    with zipfile.ZipFile(arq) as z:
        for n in z.namelist():
            b = z.read(n)
            if n.endswith(".jez"):
                with zipfile.ZipFile(io.BytesIO(b)) as z2:
                    for m in z2.namelist():
                        out.append((n + "/" + m, z2.read(m).decode("latin-1").splitlines()))
            else:
                out.append((n, b.decode("latin-1").splitlines()))
    return out


def _contagem_por_urna(arq: Path, dia: str) -> tuple[dict, dict, dict]:
    """Votos computados e habilitações no dia, por número de série da urna, e as seções que cada urna declarou.
    As linhas são deduplicadas pelo texto inteiro: um pacote de contingência pode trazer o mesmo trecho de log
    duas vezes (o log é cumulativo e cada .jez aninhado é uma cópia feita num momento)."""
    vistas: set[str] = set()
    votos: dict[str, int] = collections.Counter()
    habil: dict[str, int] = collections.Counter()
    ja_votou: dict[str, int] = collections.Counter()
    nao_encontrado: dict[str, int] = collections.Counter()
    secoes: dict[str, set[str]] = collections.defaultdict(set)
    for _, ll in partes(arq):
        for l in ll:
            if l in vistas:
                continue
            vistas.add(l)
            p = l.split("\t")
            if len(p) < 5:
                continue
            serie, msg = p[2], p[4]
            m = RE_SECAO.match(msg)
            if m and m.group(1) != "0000":
                secoes[serie].add(m.group(1))
            if not p[0].startswith(dia):
                continue
            if "O voto do eleitor foi computado" in msg:
                votos[serie] += 1
            elif "Eleitor foi habilitado" in msg:
                habil[serie] += 1
            elif "O eleitor identificado j" in msg and "votou" in msg:
                ja_votou[serie] += 1  # "O eleitor identificado já votou": segunda tentativa recusada
            elif "Eleitor n" in msg and "encontrado para o identificador" in msg:
                nao_encontrado[serie] += 1  # número que não está na lista da seção
    return votos, habil, secoes, ja_votou, nao_encontrado


def votos(*pastas: Path) -> None:
    import pandas as pd
    sec = pd.read_parquet(SECOES_PARQUET).set_index(["uf", "cd_mun", "zona", "secao"])
    regs = []
    for pasta in pastas:
        for arq in sorted(pasta.glob("*.jez")):
            m = RE_NOME.search(arq.name)
            if not m:
                print("nome fora do padrão, ignorado:", arq.name)
                continue
            t, uf, mun, zona, secao = m.groups()
            v, h, s, jv, ne = _contagem_por_urna(arq, DIA[t])
            da_secao = [u for u in set(v) | set(h) if f"{int(secao):04d}" in s.get(u, set())]
            outras = [u for u in set(v) | set(h) if u not in da_secao]
            r = sec.loc[(uf.upper(), int(mun), int(zona), int(secao))]
            regs.append(dict(grupo=pasta.name, arquivo=arq.name, turno=int(t), uf=uf.upper(), municipio=int(mun), zona=int(zona), secao=int(secao),
                             aptos_tse=int(r[f"aptos_{t}"]), comparecimento_tse=int(r[f"comp_{t}"]),
                             urnas_da_secao=" ".join(sorted(da_secao)), habilitados_log=sum(h[u] for u in da_secao),
                             votos_log=sum(v[u] for u in da_secao),
                             recusas_ja_votou=sum(jv[u] for u in da_secao), recusas_nao_e_da_secao=sum(ne[u] for u in da_secao),
                             urnas_de_outras_secoes=" ".join(f"{u}(s{'/'.join(sorted(s[u]))}:{v[u]})" for u in sorted(outras))))
    df = pd.DataFrame(regs)
    df["votos_log_menos_comparecimento"] = df.votos_log - df.comparecimento_tse
    df["votos_log_menos_aptos"] = df.votos_log - df.aptos_tse
    df.to_csv("votos_vs_aptos.csv", index=False)
    print("logs:", len(df))
    for g, d in df.groupby("grupo", sort=False):
        print(f"{g}: n={len(d)}  votos no log = comparecimento: {(d.votos_log_menos_comparecimento == 0).sum()}  "
              f"votos no log > aptos: {(d.votos_log_menos_aptos > 0).sum()}  "
              f"comparecimento/aptos: mediana {(d.comparecimento_tse / d.aptos_tse).median():.3f}, máximo {(d.comparecimento_tse / d.aptos_tse).max():.3f}")
    dif = df[df.votos_log_menos_comparecimento != 0]
    print("\nlogs em que os votos computados não batem com o comparecimento:")
    print(dif[["arquivo", "aptos_tse", "comparecimento_tse", "habilitados_log", "votos_log", "urnas_da_secao", "urnas_de_outras_secoes"]].to_string(index=False) if len(dif) else "  nenhum")


# ---------------------------------------------------------------- energia
RE_ENERGIA = re.compile(r"rede CA|Urna ligada em|desligada pela chave|Finaliza..o de aplicativo|Iniciando aplica..o - ELEI|"
                        r"Se..o Eleitoral:|conting|Inicio do Encerramento|T.tulo digitado para encerramento|Modo de carga|"
                        r"Urna operando com bateria|Bateria interna com carga", re.I)


def energia(*pacotes: Path) -> None:
    for arq in pacotes:
        t = RE_NOME.search(arq.name).group(1)
        print(f"===== {arq.name}")
        for nome, ll in partes(arq):
            print(f"--- {nome}: {len(ll)} linhas")
            votos_urna: dict[str, list[str]] = collections.defaultdict(list)
            for l in ll:
                p = l.split("\t")
                if len(p) < 5 or not p[0].startswith(DIA[t]):
                    continue
                if "O voto do eleitor foi computado" in p[4]:
                    votos_urna[p[2]].append(p[0][11:])
                elif RE_ENERGIA.search(p[4]):
                    print(f"{p[0][11:]}  urna {p[2]}  {p[4]}")
            for u, hs in votos_urna.items():
                print(f"    votos computados pela urna {u} em {DIA[t]}: {len(hs)} (das {hs[0]} às {hs[-1]})")


# ---------------------------------------------------------------- zonas
def zonas(arvor: Path) -> None:
    import gzip
    import pandas as pd
    nome = arvor / "mesarios_votos_por_secao.csv"
    f = gzip.open(nome.with_suffix(".csv.gz"), "rt", encoding="utf-8") if not nome.exists() else open(nome, encoding="utf-8")
    rep = {(r["turno"], r["uf"].upper(), int(r["mun"]), int(r["zona"]), int(r["secao"])) for r in csv.DictReader(f)}
    f.close()
    sec = pd.read_parquet(SECOES_PARQUET)
    faixas = [-1e9, -20, -12, -6, -2, 2, 6, 12, 20, 1e9]
    rotulos = ["−20 ou menos", "−20 a −12", "−12 a −6", "−6 a −2", "−2 a +2", "+2 a +6", "+6 a +12", "+12 a +20", "+20 ou mais"]
    saida = []
    for t in "12":
        d = sec[sec[f"tem_votos_{t}"] & (sec[f"validos_{t}"] > 0)].copy()
        d["rep"] = [(t, uf, m, z, s) in rep for uf, m, z, s in zip(d.uf, d.cd_mun, d.zona, d.secao)]
        g = d.groupby(["uf", "cd_mun", "nm_municipio", "zona", "rep"]).agg(a=(f"a_{t}", "sum"), b=(f"b_{t}", "sum"), validos=(f"validos_{t}", "sum"),
                                                  comp=(f"comp_{t}", "sum"), aptos=(f"aptos_{t}", "sum"), secoes=("secao", "size"))
        g["vantagem"] = 100 * (g.a - g.b) / g.validos
        g["comparecimento"] = 100 * g.comp / g.aptos
        w = g.unstack("rep").dropna()
        w = pd.DataFrame(dict(turno=int(t), secoes_com_repeticao=w[("secoes", True)], secoes_demais=w[("secoes", False)],
                              vantagem_lula_com_repeticao=w[("vantagem", True)], vantagem_lula_demais=w[("vantagem", False)],
                              comparecimento_com_repeticao=w[("comparecimento", True)], comparecimento_demais=w[("comparecimento", False)]),
                         index=w.index).reset_index()
        w["diferenca_vantagem"] = w.vantagem_lula_com_repeticao - w.vantagem_lula_demais
        w["diferenca_comparecimento"] = w.comparecimento_com_repeticao - w.comparecimento_demais
        saida.append(w)
        x = w.diferenca_vantagem
        print(f"T{t}: {len(w)} zonas (por município) com os dois grupos; vantagem de Lula sobre Flávio (pontos dos válidos) nas seções com repetição menos "
              f"nas demais da zona: mediana {x.median():+.2f}, média {x.mean():+.2f}; favorece Lula em {(x > 0).sum()} zonas, "
              f"Flávio em {(x < 0).sum()}, igual em {(x == 0).sum()}; comparecimento: mediana {w.diferenca_comparecimento.median():+.2f}")
        print("   faixas:", list(zip(rotulos, pd.cut(x, faixas, labels=rotulos).value_counts().reindex(rotulos).tolist())))
        tot = d.groupby("rep")[[f"a_{t}", f"b_{t}", f"validos_{t}", f"comp_{t}", f"aptos_{t}"]].sum()
        for r, nome_g in [(True, "com repetição"), (False, "demais")]:
            l = tot.loc[r]
            print(f"   seções {nome_g}: Lula {int(l[f'a_{t}']):,} ({100 * l[f'a_{t}'] / l[f'validos_{t}']:.1f}% dos válidos), "
                  f"Flávio {int(l[f'b_{t}']):,} ({100 * l[f'b_{t}'] / l[f'validos_{t}']:.1f}%), comparecimento {100 * l[f'comp_{t}'] / l[f'aptos_{t}']:.1f}%")
    pd.concat(saida).to_csv("zonas_diferencas.csv", index=False, float_format="%.3f")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")  # o console do Windows é cp1252 e não tem o sinal de menos (U+2212)
    cmd, args = sys.argv[1], [Path(a) for a in sys.argv[2:]]
    {"baixar": baixar, "pares": pares, "amostra": amostra, "dv": dv, "votos": votos, "energia": energia, "zonas": zonas}[cmd](*args)
