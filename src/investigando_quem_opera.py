"""Conferência da aba Investigando: reel "Quem opera a urna" (@leo.defant, 01/12/2026), sobre o registro
de mesários e as habilitações de eleitores nos logs das urnas.

Lê os mesmos logs de urna da conferência anterior (src/investigando_mesarios.py: 300 seções sorteadas
por turno, arquivos log.jez do TSE) e mede o que o vídeo afirma:

  mensagens     lista os modelos de mensagem do log (dígitos trocados por #) que falam de mesário,
                biometria, habilitação ou registro, com a contagem no dia da eleição em cada turno
  habilitacoes  classifica cada "Eleitor foi habilitado" pelo que o log registrou antes dele: digital do
                próprio eleitor reconhecida; eleitor sem biometria no cadastro (a urna confere o ano de
                nascimento); ou habilitação manual depois de quatro tentativas de digital, separada pelo
                resultado da digital do mesário (a de um mesário registrado, a de um mesário que é eleitor
                da seção, um dedo que não é de nenhum mesário registrado). Por seção, conta os mesários
                registrados, quantos "são eleitores da seção", se houve conferência da biometria do
                mesário, se houve voto antes do primeiro registro e se o operador cancelou o registro.
                Grava habilitacoes_por_tipo.txt, secoes.csv e um sorteio (bootstrap) das porcentagens.
  fragilidade   mede, nos 600 logs, quantos eleitores cada dedo desconhecido liberou por seção e a hora do dia
                de cada tipo de habilitação, e, nas 499 mil seções do BWeb do 2º turno, se a taxa de habilitação
                manual acompanha um comparecimento maior do que o das outras seções da mesma zona (a marca
                que votos dados por eleitores ausentes deixariam) ou uma vantagem diferente entre os candidatos
  bweb          cruza, seção por seção, a contagem de habilitações manuais do log com o campo
                QT_ELEI_BIOM_SEM_HABILITACAO do BWeb do 2º turno, e soma o campo no país
                (precisa de pandas: usar o venv de ~/dados-tse)

Uso:
  python src/investigando_quem_opera.py mensagens <pasta_logs> <saida.txt>
  python src/investigando_quem_opera.py habilitacoes <pasta_logs> <pasta_saida>
  python src/investigando_quem_opera.py bweb <pasta_bweb_2t> <pasta_saida>/secoes.csv <saida.csv>
  python src/investigando_quem_opera.py fragilidade <pasta_logs> <pasta_bweb_2t> <secoes_2026.parquet> <pasta_saida>

Os resultados usados na aba estão em docs/investigando/arquivo/instagram_DgYxkXSxiRu/evidencias/.
"""
from __future__ import annotations

import collections
import csv
import json
import random
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from investigando_mesarios import DIA, partes  # noqa: E402

RE_REG = re.compile(r"Mes.rio (\d{12}) registrado")
RE_ELEITOR_SECAO = re.compile(r"Mes.rio (\d{12}) (n.o )?. eleitor da se")
CHAVES = re.compile(r"mes.ri|biometr|habilita|digital|operador|registro|identificador|senha|t.tulo|dado digitado|nascimento", re.I)


def eventos_do_dia(arq: Path, dia: str) -> list[tuple[str, str]]:
    """(hora, mensagem) de cada linha do dia da eleição, deduplicadas, na ordem do arquivo."""
    vistas: set[str] = set()
    out = []
    for _, ll in partes(arq):
        for l in ll:
            if l in vistas:
                continue
            vistas.add(l)
            p = l.split("\t")
            if len(p) < 5 or not p[0].startswith(dia):
                continue
            out.append((p[0][11:], p[4]))
    return out


def mensagens(pasta: Path, saida: Path) -> None:
    cont = {"1": collections.Counter(), "2": collections.Counter()}
    n = {"1": 0, "2": 0}
    for arq in sorted(pasta.glob("t*.jez")):
        turno = arq.name[1]
        n[turno] += 1
        for _, msg in eventos_do_dia(arq, DIA[turno]):
            if CHAVES.search(msg):
                cont[turno][re.sub(r"\d+", "#", msg)] += 1
    todos = collections.Counter()
    for t in cont:
        todos.update(cont[t])
    with open(saida, "w", encoding="utf-8", newline="\n") as f:
        f.write(f"Modelos de mensagem do log de urna (dígitos trocados por #) sobre mesário, biometria, habilitação e registro.\n"
                f"Contagem no dia da eleição em {n['1']} seções sorteadas do 1º turno e {n['2']} do 2º.\n\n"
                f"{'1º turno':>9} {'2º turno':>9}  mensagem\n")
        for msg, _ in todos.most_common():
            f.write(f"{cont['1'][msg]:9d} {cont['2'][msg]:9d}  {msg}\n")
    print("gravado", saida, len(todos), "modelos")


def _classificar(arq: Path, turno: str) -> tuple[dict, collections.Counter, list, list]:
    ev = eventos_do_dia(arq, DIA[turno])
    registrados: list[str] = []
    e_eleitor: set[str] = set()
    nao_eleitor: set[str] = set()
    primeiro_registro = primeiro_voto = None
    cancelou_antes = False
    conferencias = 0
    tipo = None
    mesario_ev: list[str] = []
    habil: collections.Counter = collections.Counter()
    zeros = []
    dedo_novo_sem_habilitar = 0
    for i, (hora, msg) in enumerate(ev):
        m = RE_REG.search(msg)
        if m:
            if m.group(1) not in registrados:
                registrados.append(m.group(1))
            if primeiro_registro is None:
                primeiro_registro = hora
            if re.fullmatch(r"0{7,}\d{0,5}", m.group(1)):
                zeros.append(m.group(1))
        m = RE_ELEITOR_SECAO.search(msg)
        if m:
            (nao_eleitor if m.group(2) else e_eleitor).add(m.group(1))
        if "Realizada a confer" in msg:
            conferencias += 1
        if "Operador cancelou o registro de mes" in msg and primeiro_voto is None and primeiro_registro is None:
            cancelou_antes = True
        if "Tipo de habilita" in msg:
            tipo = "biometrica" if "biom" in msg else "outro"
        elif "dado pessoal do eleitor para habilita" in msg:
            tipo = "manual"
        elif "igual ao do cadastro" in msg and tipo is None:
            tipo = "sem biometria no cadastro (ano de nascimento conferido)"
        elif "Solicita digital do mes" in msg:
            mesario_ev.append("pediu digital do mesário")
        elif "encontrada nos arquivos coletados" in msg:
            mesario_ev.append("digital de mesário registrado")
        elif "encontrada em eleitores" in msg:
            mesario_ev.append("digital de mesário que é eleitor da seção")
        elif "bate com uma digital gravada ap" in msg:
            mesario_ev.append("dedo que não é de mesário registrado, já guardado antes no dia")
        elif "vai salvar a digital em novo arquivo" in msg:
            mesario_ev.append("dedo que não é de mesário registrado, guardado agora")
        elif "Eleitor foi habilitado" in msg:
            if primeiro_voto is None:
                primeiro_voto = hora
            if tipo == "biometrica":
                chave = "digital do próprio eleitor reconhecida"
            else:
                conc = [e for e in mesario_ev if e.startswith("digital") or e.startswith("dedo")]
                base = tipo or "sem tipo registrado"
                if base == "manual":
                    chave = "manual: " + (conc[-1] if conc else "sem resultado da digital do mesário")
                else:
                    chave = base
            habil[chave] += 1
            tipo = None
            mesario_ev = []
        elif "Habilita" in msg and "cancelada" in msg:
            if any(e.endswith("guardado agora") for e in mesario_ev):
                dedo_novo_sem_habilitar += 1
            tipo = None
            mesario_ev = []
    s = {"arquivo": arq.name, "turno": turno, "mesarios_registrados": len(registrados),
         "mesarios_eleitores_da_secao": len(e_eleitor), "mesarios_nao_eleitores": len(nao_eleitor),
         "conferencias_biometria_mesario": conferencias, "primeiro_registro": primeiro_registro or "",
         "primeira_habilitacao": primeiro_voto or "",
         "voto_antes_do_primeiro_registro": primeiro_registro is None or (primeiro_voto is not None and primeiro_voto < primeiro_registro),
         "operador_cancelou_registro_antes_de_votar": cancelou_antes, "habilitacoes": sum(habil.values()),
         "dedo_novo_sem_habilitar": dedo_novo_sem_habilitar}
    return s, habil, zeros, ev


def habilitacoes(pasta: Path, saida: Path) -> None:
    saida.mkdir(parents=True, exist_ok=True)
    tot = {"1": collections.Counter(), "2": collections.Counter()}
    secoes: dict[str, list] = {"1": [], "2": []}
    por_secao: dict[str, list] = {"1": [], "2": []}
    zeros = []
    exemplos: dict[str, list] = {}
    for arq in sorted(pasta.glob("t*.jez")):
        turno = arq.name[1]
        s, habil, z, ev = _classificar(arq, turno)
        tot[turno].update(habil)
        secoes[turno].append(s)
        por_secao[turno].append(habil)
        zeros += [(arq.name, n) for n in z]
        if "registro" not in exemplos:
            ini = next((i for i, (h, m) in enumerate(ev) if "Registrando mes" in m and "antes" in m), None)
            if ini is not None:
                exemplos["registro"] = ev[ini:ini + 26]
        for i, (h, m) in enumerate(ev):
            if "manual" not in exemplos and "vai salvar a digital em novo arquivo" in m:
                exemplos["manual"] = ev[max(0, i - 14):i + 3]
            if "sem biometria" not in exemplos and "igual ao do cadastro" in m:
                exemplos["sem biometria"] = ev[max(0, i - 4):i + 3]
            if "nao confere" not in exemplos and "Dado digitado n" in m:
                exemplos["nao confere"] = ev[max(0, i - 3):i + 8]
    chaves = sorted({k for t in tot for k in tot[t]})
    linhas = []
    for t in ("1", "2"):
        ss = secoes[t]
        n = len(ss)
        tot_h = sum(tot[t].values())
        linhas.append(f"\n=== {t}º turno: {n} seções sorteadas, {tot_h} habilitações de eleitor ===")
        for k, v in tot[t].most_common():
            linhas.append(f"{v:8d} {100 * v / tot_h:6.2f}%  {k}")
        # bootstrap por seção (2.000 sorteios com reposição) para o intervalo de 95% de cada porcentagem
        rnd = random.Random(2026)
        amostras: dict[str, list] = {k: [] for k in chaves}
        for _ in range(2000):
            sorteio = [por_secao[t][rnd.randrange(n)] for _ in range(n)]
            th = sum(sum(h.values()) for h in sorteio)
            for k in chaves:
                amostras[k].append(100 * sum(h[k] for h in sorteio) / th)
        linhas.append("intervalo de 95% (bootstrap por seção, 2.000 sorteios):")
        for k in chaves:
            a = sorted(amostras[k])
            linhas.append(f"   {a[50]:6.2f}% a {a[1949]:6.2f}%  {k}")
        manual = sum(v for k, v in tot[t].items() if k.startswith("manual"))
        linhas.append(f"habilitações manuais (quatro tentativas de digital do eleitor e dado pessoal conferido): {manual} ({100 * manual / tot_h:.2f}%)")
        for k, v in tot[t].items():
            if k.startswith("manual"):
                linhas.append(f"   {100 * v / manual:6.1f}% das manuais  {k}")
        sem_el = sum(1 for s in ss if s["mesarios_eleitores_da_secao"] == 0)
        sem_conf = sum(1 for s in ss if s["conferencias_biometria_mesario"] == 0)
        reg = sum(s["mesarios_registrados"] for s in ss)
        el = sum(s["mesarios_eleitores_da_secao"] for s in ss)
        nel = sum(s["mesarios_nao_eleitores"] for s in ss)
        linhas.append(f"mesários registrados (números distintos por seção): {reg}, média {reg / n:.2f} por seção; "
                      f"'é eleitor da seção' {el}, 'não é eleitor da seção' {nel} ({100 * nel / (el + nel):.1f}%)")
        linhas.append(f"seções sem nenhum mesário 'é eleitor da seção': {sem_el} ({100 * sem_el / n:.1f}%)")
        linhas.append(f"seções sem nenhuma 'Realizada a conferência da biometria do mesário': {sem_conf} ({100 * sem_conf / n:.1f}%)")
        antes = [s for s in ss if s["voto_antes_do_primeiro_registro"]]
        linhas.append(f"seções com habilitação de eleitor antes do primeiro registro de mesário: {len(antes)} ({100 * len(antes) / n:.2f}%): "
                      + "; ".join(f"{s['arquivo']} (1ª habilitação {s['primeira_habilitacao']}, 1º registro {s['primeiro_registro'] or 'nenhum'}, {s['mesarios_registrados']} mesários)" for s in antes))
        linhas.append(f"seções sem nenhum mesário registrado no dia: {sum(1 for s in ss if s['mesarios_registrados'] == 0)}")
        linhas.append(f"seções em que o operador cancelou o registro de mesários antes da primeira habilitação: {sum(1 for s in ss if s['operador_cancelou_registro_antes_de_votar'])}")
        linhas.append(f"habilitações canceladas depois de a urna guardar um dedo desconhecido: {sum(s['dedo_novo_sem_habilitar'] for s in ss)}")
    linhas.append(f"\nnúmeros de mesário formados só por zeros e até 5 dígitos finais: {zeros or 'nenhum na amostra'}")
    for nome, titulo in (("registro", "registro de mesários antes da votação"), ("sem biometria", "eleitor sem biometria no cadastro"),
                         ("manual", "habilitação manual com dedo que não é de mesário registrado"), ("nao confere", "dado pessoal do eleitor que não confere")):
        linhas.append(f"\n--- exemplo: {titulo} ---")
        linhas += [f"{h} {m}" for h, m in exemplos.get(nome, [])]
    texto = "\n".join(linhas) + "\n"
    (saida / "habilitacoes_por_tipo.txt").write_text(texto, encoding="utf-8", newline="\n")
    print(texto)
    campos = list(secoes["1"][0].keys()) + chaves
    with open(saida / "secoes.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=campos)
        w.writeheader()
        for t in ("1", "2"):
            for s, h in zip(secoes[t], por_secao[t]):
                w.writerow({**s, **{k: h.get(k, 0) for k in chaves}})
    print("gravado", saida / "secoes.csv")


def bweb(pasta_zips: Path, secoes_csv: Path, saida: Path) -> None:
    import glob
    import io
    import zipfile

    import pandas as pd

    chave = {}
    with open(secoes_csv, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["turno"] != "2":
                continue
            _, uf, mun, zona, secao = r["arquivo"][:-4].split("_")
            chave[(uf.upper(), int(mun), int(zona), int(secao))] = r
    cols = ["SG_UF", "CD_MUNICIPIO", "NR_ZONA", "NR_SECAO", "QT_COMPARECIMENTO", "QT_ELEI_BIOM_SEM_HABILITACAO"]
    tot_comp = tot_biom = n = 0
    linhas = []
    for z in sorted(glob.glob(str(pasta_zips / "*.zip"))):
        with zipfile.ZipFile(z) as zf:
            nome = [x for x in zf.namelist() if x.endswith(".csv")][0]
            df = pd.read_csv(io.BytesIO(zf.read(nome)), sep=";", encoding="latin-1", usecols=cols, dtype={"QT_ELEI_BIOM_SEM_HABILITACAO": str})
        df = df.drop_duplicates(["SG_UF", "CD_MUNICIPIO", "NR_ZONA", "NR_SECAO"])
        df["biom"] = pd.to_numeric(df["QT_ELEI_BIOM_SEM_HABILITACAO"], errors="coerce").fillna(0).astype(int)
        tot_comp += int(df.QT_COMPARECIMENTO.sum())
        tot_biom += int(df.biom.sum())
        n += len(df)
        for r in df.itertuples(index=False):
            k = (r.SG_UF, int(r.CD_MUNICIPIO), int(r.NR_ZONA), int(r.NR_SECAO))
            if k in chave:
                s = chave[k]
                manual = sum(int(v) for kk, v in s.items() if kk.startswith("manual"))
                linhas.append((s["arquivo"], int(r.QT_COMPARECIMENTO), int(s["habilitacoes"]), int(r.biom), manual,
                               int(s.get("sem biometria no cadastro (ano de nascimento conferido)", 0)), int(s.get("digital do próprio eleitor reconhecida", 0))))
    out = pd.DataFrame(linhas, columns=["arquivo", "comparecimento_bweb", "habilitacoes_log", "biom_sem_habilitacao_bweb",
                                        "manuais_log", "sem_biometria_no_cadastro_log", "biometrica_log"])
    out.to_csv(saida, index=False)
    print(f"BWeb 2º turno: {n} seções; comparecimento {tot_comp}; QT_ELEI_BIOM_SEM_HABILITACAO {tot_biom} ({100 * tot_biom / tot_comp:.2f}%)")
    print(f"{len(out)} seções cruzadas; comparecimento igual às habilitações do log em {int((out.comparecimento_bweb == out.habilitacoes_log).sum())}")
    print(f"campo do BWeb igual às habilitações manuais do log em {int((out.biom_sem_habilitacao_bweb == out.manuais_log).sum())} seções; "
          f"somas {int(out.biom_sem_habilitacao_bweb.sum())} e {int(out.manuais_log.sum())}")
    print(out[out.biom_sem_habilitacao_bweb != out.manuais_log].to_string())


def fragilidade(pasta_logs: Path, pasta_zips: Path, parquet: Path, saida: Path) -> None:
    """Mede o que cercaria o cenário "alguém na mesa habilita eleitores ausentes e vota por eles":
    nos 600 logs, quantos eleitores cada dedo desconhecido liberou por seção e a hora do dia de cada tipo
    de habilitação; nas 499 mil seções do BWeb do 2º turno, se a taxa de habilitação manual acompanha um
    comparecimento maior do que o das outras seções da mesma zona e uma vantagem diferente entre os
    candidatos. Grava fragilidade_por_secao.csv, fragilidade_hora_do_dia.csv e fragilidade_bweb_decis.csv."""
    import glob
    import io
    import zipfile

    import pandas as pd

    saida.mkdir(parents=True, exist_ok=True)
    linhas_sec = []
    horas: dict[tuple, int] = collections.Counter()
    for arq in sorted(pasta_logs.glob("t*.jez")):
        turno = arq.name[1]
        ev = eventos_do_dia(arq, DIA[turno])
        tipo = None
        conc = None
        novos = autoriz_desc = manuais = total = ja_votou = 0
        ult_hora_desc = ""
        for hora, msg in ev:
            if "Tipo de habilita" in msg:
                tipo = "digital do eleitor" if "biom" in msg else "outro"
            elif "dado pessoal do eleitor para habilita" in msg:
                tipo = "manual"
            elif "igual ao do cadastro" in msg and tipo is None:
                tipo = "sem biometria no cadastro"
            elif "encontrada nos arquivos coletados" in msg or "encontrada em eleitores" in msg:
                conc = "manual: mesário registrado"
            elif "bate com uma digital gravada ap" in msg:
                conc = "manual: dedo desconhecido"
            elif "vai salvar a digital em novo arquivo" in msg:
                conc = "manual: dedo desconhecido"
                novos += 1
            elif "O eleitor identificado j" in msg and "votou" in msg:
                ja_votou += 1
            elif "Eleitor foi habilitado" in msg:
                total += 1
                if tipo == "manual":
                    manuais += 1
                    k = conc or "manual: sem resultado"
                    if k == "manual: dedo desconhecido":
                        autoriz_desc += 1
                        ult_hora_desc = hora
                else:
                    k = tipo or "sem tipo"
                horas[(turno, int(hora[:2]), k)] += 1
                tipo = conc = None
            elif "Habilita" in msg and "cancelada" in msg:
                tipo = conc = None
        linhas_sec.append({"arquivo": arq.name, "turno": turno, "habilitacoes": total, "manuais": manuais,
                           "dedos_desconhecidos_guardados": novos, "autorizacoes_por_dedo_desconhecido": autoriz_desc,
                           "autorizacoes_por_dedo_guardado": autoriz_desc / novos if novos else 0,
                           "ultima_autorizacao_dedo_desconhecido": ult_hora_desc, "eleitor_ja_votou": ja_votou})
    sec = pd.DataFrame(linhas_sec)
    sec.to_csv(saida / "fragilidade_por_secao.csv", index=False)
    h = pd.DataFrame([{"turno": t, "hora": hh, "tipo": k, "habilitacoes": n} for (t, hh, k), n in sorted(horas.items())])
    h.to_csv(saida / "fragilidade_hora_do_dia.csv", index=False)
    print("=== dedos desconhecidos por seção (600 logs) ===")
    for t in ("1", "2"):
        s = sec[sec.turno == t]
        a = s.autorizacoes_por_dedo_desconhecido
        print(f"{t}º turno: seções com 0: {(a == 0).sum()}, 1-4: {((a >= 1) & (a <= 4)).sum()}, 5-9: {((a >= 5) & (a <= 9)).sum()}, "
              f"10-19: {((a >= 10) & (a <= 19)).sum()}, 20+: {(a >= 20).sum()}; máximo {a.max()} ({s.loc[a.idxmax(), 'arquivo']}, "
              f"{s.loc[a.idxmax(), 'dedos_desconhecidos_guardados']} dedos, {s.loc[a.idxmax(), 'habilitacoes']} habilitações); "
              f"dedos guardados por seção: média {s.dedos_desconhecidos_guardados.mean():.2f}, máximo {s.dedos_desconhecidos_guardados.max()}; "
              f"autorizações por dedo guardado: média {(a.sum() / s.dedos_desconhecidos_guardados.sum()):.2f}")
    print("\n=== hora do dia (% das habilitações de cada tipo, 2º turno) ===")
    h2 = h[h.turno == "2"].pivot_table(index="hora", columns="tipo", values="habilitacoes", aggfunc="sum").fillna(0)
    pct = (100 * h2 / h2.sum()).round(1)
    print(pct.to_string())
    tarde = h2.loc[h2.index >= 16].sum() / h2.sum() * 100
    print("parte depois das 16h:", tarde.round(1).to_dict())

    # BWeb nacional
    cols = ["SG_UF", "CD_MUNICIPIO", "NR_ZONA", "NR_SECAO", "QT_COMPARECIMENTO", "QT_ELEI_BIOM_SEM_HABILITACAO"]
    partes_bw = []
    for z in sorted(glob.glob(str(pasta_zips / "*.zip"))):
        with zipfile.ZipFile(z) as zf:
            nome = [x for x in zf.namelist() if x.endswith(".csv")][0]
            df = pd.read_csv(io.BytesIO(zf.read(nome)), sep=";", encoding="latin-1", usecols=cols, dtype={"QT_ELEI_BIOM_SEM_HABILITACAO": str})
        df = df.drop_duplicates(["SG_UF", "CD_MUNICIPIO", "NR_ZONA", "NR_SECAO"])
        df["manual"] = pd.to_numeric(df["QT_ELEI_BIOM_SEM_HABILITACAO"], errors="coerce").fillna(0).astype(int)
        partes_bw.append(df[["SG_UF", "CD_MUNICIPIO", "NR_ZONA", "NR_SECAO", "QT_COMPARECIMENTO", "manual"]])
    bw = pd.concat(partes_bw)
    bw.columns = ["uf", "cd_mun", "zona", "secao", "comp_bweb", "manual"]
    sc = pd.read_parquet(parquet, columns=["uf", "cd_mun", "zona", "secao", "aptos_2", "comp_2", "a_2", "b_2", "validos_2", "exterior"])
    sc = sc[(sc.exterior == 0) | (sc.exterior == False)]  # noqa: E712
    for c in ("cd_mun", "zona", "secao"):
        sc[c] = sc[c].astype(int)
        bw[c] = bw[c].astype(int)
    d = sc.merge(bw, on=["uf", "cd_mun", "zona", "secao"], how="inner")
    d = d[(d.aptos_2 > 0) & (d.comp_2 > 0) & (d.validos_2 > 0)].copy()
    d["taxa_manual"] = 100 * d.manual / d.comp_2
    d["comparecimento"] = 100 * d.comp_2 / d.aptos_2
    d["vantagem"] = 100 * (d.a_2 - d.b_2) / d.validos_2
    g = d.groupby(["uf", "cd_mun", "zona"])
    for v in ("comparecimento", "vantagem", "taxa_manual"):
        soma, n = g[v].transform("sum"), g[v].transform("count")
        d[v + "_zona"] = (soma - d[v]) / (n - 1)
    d = d[g["comparecimento"].transform("count") >= 2].copy()
    d["res_comp"] = d.comparecimento - d.comparecimento_zona
    d["res_vant"] = d.vantagem - d.vantagem_zona
    d["res_manual"] = d.taxa_manual - d.taxa_manual_zona
    d["decil"] = pd.qcut(d.taxa_manual.rank(method="first"), 10, labels=False) + 1
    dec = d.groupby("decil").agg(secoes=("taxa_manual", "size"), taxa_manual_min=("taxa_manual", "min"), taxa_manual_max=("taxa_manual", "max"),
                                 taxa_manual_media=("taxa_manual", "mean"), comparecimento=("comparecimento", "mean"),
                                 comparecimento_menos_zona=("res_comp", "mean"), vantagem_menos_zona=("res_vant", "mean")).round(2)
    faixas = [("todas", d), ("taxa manual acima de 20%", d[d.taxa_manual >= 20]), ("taxa manual acima de 30%", d[d.taxa_manual >= 30]),
              ("taxa manual acima de 50%", d[d.taxa_manual >= 50]), ("taxa manual 10 pontos acima da zona", d[d.res_manual >= 10]), ("decil 10 (taxa manual acima de 11,8%)", d[d.decil == 10])]
    extra = pd.DataFrame([{"faixa": r, "secoes": len(x), "taxa_manual_media": x.taxa_manual.mean(), "comparecimento": x.comparecimento.mean(),
                           "comparecimento_menos_zona": x.res_comp.mean(), "vantagem_menos_zona": x.res_vant.mean(),
                           "mediana_comparecimento_menos_zona": x.res_comp.median(),
                           "votos_a_mais_se_comparecimento_fosse_o_da_zona": (x.res_comp / 100 * x.aptos_2).sum(),
                           "votos_de_vantagem_a_mais_que_a_zona": (x.res_vant / 100 * x.validos_2).sum()} for r, x in faixas]).round(2)
    dec.to_csv(saida / "fragilidade_bweb_decis.csv")
    extra.to_csv(saida / "fragilidade_bweb_faixas.csv", index=False)
    print(f"\n=== BWeb 2º turno: {len(d)} seções com zona de 2 ou mais seções ===")
    print(dec.to_string())
    print(extra.to_string())
    print("correlação (Spearman) da taxa manual com: comparecimento menos zona", round(d.taxa_manual.corr(d.res_comp, method="spearman"), 3),
          "; vantagem menos zona", round(d.taxa_manual.corr(d.res_vant, method="spearman"), 3))
    print("correlação dentro da zona (taxa manual menos zona x comparecimento menos zona):", round(d.res_manual.corr(d.res_comp, method="spearman"), 3),
          "; x vantagem menos zona:", round(d.res_manual.corr(d.res_vant, method="spearman"), 3))

if __name__ == "__main__":
    cmd, args = sys.argv[1], [Path(a) for a in sys.argv[2:]]
    {"mensagens": mensagens, "habilitacoes": habilitacoes, "bweb": bweb, "fragilidade": fragilidade}[cmd](*args)
