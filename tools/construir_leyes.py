import re, json, os, collections, unicodedata

SRC = os.environ.get('LEYES_SRC', 'txt')
OUT = os.environ.get('LEYES_OUT', 'site/data')
os.makedirs(OUT, exist_ok=True)

B = 'https://www.diputados.gob.mx/LeyesBiblio/'
S = 'https://www.sat.gob.mx/minisitio/NormatividadRMFyRGCE/documentos2026/'
DOCS = [
 # code, file, name, group, kind, parent, url
 ('CFF','CFF','Código Fiscal de la Federación','Fiscal','ley',None,B+'pdf/CFF.pdf'),
 ('LISR','LISR','Ley del Impuesto sobre la Renta','Fiscal','ley',None,B+'pdf/LISR.pdf'),
 ('LIVA','LIVA','Ley del Impuesto al Valor Agregado','Fiscal','ley',None,B+'pdf/LIVA.pdf'),
 ('LIEPS','LIEPS','Ley del Impuesto Especial sobre Producción y Servicios','Fiscal','ley',None,B+'pdf/LIEPS.pdf'),
 ('LFD','LFD','Ley Federal de Derechos','Fiscal','ley',None,B+'pdf/LFD.pdf'),
 ('LIF2026','LIF_2026','Ley de Ingresos de la Federación para el Ejercicio Fiscal de 2026','Paquete fiscal','ley',None,B+'pdf/LIF_2026.pdf'),
 ('LIF2027','LIF_2027','Ley de Ingresos de la Federación para el Ejercicio Fiscal de 2027','Paquete fiscal','ley',None,B+'pdf/LIF_2027.pdf'),
 ('DLISR2027','LISR','Decreto de reforma a la LISR (DOF 13-11-2026): disposiciones de vigencia transitoria','Paquete fiscal','decreto','LISR',B+'pdf/LISR.pdf'),
 ('DLFD2027','LFD','Decreto de reforma a la LFD (DOF 13-11-2026): disposiciones transitorias','Paquete fiscal','decreto','LFD',B+'pdf/LFD.pdf'),
 ('CCom','CCom','Código de Comercio','Comercial','ley',None,B+'pdf/CCom.pdf'),
 ('LGSM','LGSM','Ley General de Sociedades Mercantiles','Comercial','ley',None,B+'pdf/LGSM.pdf'),
 ('LGTOC','LGTOC','Ley General de Títulos y Operaciones de Crédito','Comercial','ley',None,B+'pdf/LGTOC.pdf'),
 ('LA','LAdua','Ley Aduanera','Comercio exterior','ley',None,B+'pdf/LAdua.pdf'),
 ('LCE','LCE','Ley de Comercio Exterior','Comercio exterior','ley',None,B+'pdf/LCE.pdf'),
 ('LIGIE','LIGIE_2022','Ley de los Impuestos Generales de Importación y de Exportación','Comercio exterior','ley',None,B+'pdf/LIGIE_2022.pdf'),
 ('RCFF','Reg_CFF','Reglamento del Código Fiscal de la Federación','Reglamentos','reg','CFF',B+'regley/Reg_CFF.pdf'),
 ('RLISR','Reg_LISR_060516','Reglamento de la Ley del Impuesto sobre la Renta','Reglamentos','reg','LISR',B+'regley/Reg_LISR_060516.pdf'),
 ('RLIVA','Reg_LIVA_250914','Reglamento de la Ley del Impuesto al Valor Agregado','Reglamentos','reg','LIVA',B+'regley/Reg_LIVA_250914.pdf'),
 ('RLIEPS','Reg_LIEPS','Reglamento de la Ley del IEPS','Reglamentos','reg','LIEPS',B+'regley/Reg_LIEPS.pdf'),
 ('RLA','Reg_LAdua','Reglamento de la Ley Aduanera','Reglamentos','reg','LA',B+'regley/Reg_LAdua.pdf'),
 ('RLCE','Reg_LCE','Reglamento de la Ley de Comercio Exterior','Reglamentos','reg','LCE',B+'regley/Reg_LCE.pdf'),
 ('LFT','LFT','Ley Federal del Trabajo','Laboral y seguridad social','ley',None,B+'pdf/LFT.pdf'),
 ('LSS','LSS','Ley del Seguro Social','Laboral y seguridad social','ley',None,B+'pdf/LSS.pdf'),
 ('LINFONAVIT','LIFNVT','Ley del Instituto del Fondo Nacional de la Vivienda para los Trabajadores','Laboral y seguridad social','ley',None,B+'pdf/LIFNVT.pdf'),
 ('RACERF','Reg_LSS_MACERF','Reglamento de la LSS en materia de Afiliación, Clasificación de Empresas, Recaudación y Fiscalización','Reglamentos','reg','LSS',B+'regley/Reg_LSS_MACERF.pdf'),
 ('RMF','RMF','Resolución Miscelánea Fiscal 2026 (compilada a la 3a. modificación)','Reglas SAT','regla',None,S+'rmf/compiladas/Compilado_Tercera_Modificacion_a_la-Resolucion_Miscelanea_Fiscal_para_2026.pdf'),
 ('RGCE','RGCE','Reglas Generales de Comercio Exterior 2026 (compiladas a la 2a. modificación)','Reglas SAT','regla',None,S+'rmf/compiladas/Compilado2daRMRGCEpara2026.pdf'),
]
# Ajustes que guarda el actualizador automático (URL, nombre o etiqueta de vigencia nuevos)
_FJ = os.environ.get('LEYES_FUENTES', 'tools/fuentes.json')
OVR = json.load(open(_FJ, encoding='utf-8')) if os.path.exists(_FJ) else {}
DOCS = [(c, f, OVR.get(c, {}).get('name', n), g, k, p, OVR.get(c, {}).get('url', u)) for c, f, n, g, k, p, u in DOCS]
CODES = {d[0] for d in DOCS}

# law designators -> code
DESIG = [
 (r'C[óo]digo Fiscal de la Federaci[óo]n|\bCFF\b', 'CFF'),
 (r'Reglamento del C[óo]digo Fiscal de la Federaci[óo]n|\bRCFF\b|Reglamento del CFF', 'RCFF'),
 (r'Reglamento de la Ley del Impuesto sobre la Renta|\bRLISR\b|Reglamento de la Ley del ISR', 'RLISR'),
 (r'Reglamento de la Ley del Impuesto al Valor Agregado|\bRLIVA\b|Reglamento de la Ley del IVA', 'RLIVA'),
 (r'Reglamento de la Ley del Impuesto Especial sobre Producci[óo]n y Servicios|\bRLIEPS\b|Reglamento de la Ley del IEPS', 'RLIEPS'),
 (r'Reglamento de la Ley Aduanera|\bRLA\b', 'RLA'),
 (r'Reglamento de la Ley de Comercio Exterior|\bRLCE\b', 'RLCE'),
 (r'Ley del Impuesto sobre la Renta|\bLISR\b|Ley del ISR', 'LISR'),
 (r'Ley del Impuesto al Valor Agregado|\bLIVA\b|Ley del IVA', 'LIVA'),
 (r'Ley del Impuesto Especial sobre Producci[óo]n y Servicios|\bLIEPS\b|Ley del IEPS', 'LIEPS'),
 (r'Ley Federal de Derechos|\bLFD\b', 'LFD'),
 (r'C[óo]digo de Comercio', 'CCom'),
 (r'Ley General de Sociedades Mercantiles|\bLGSM\b', 'LGSM'),
 (r'Ley General de T[íi]tulos y Operaciones de Cr[ée]dito|\bLGTOC\b', 'LGTOC'),
 (r'Ley Aduanera|\bLA\b', 'LA'),
 (r'Ley de Comercio Exterior|\bLCE\b', 'LCE'),
 (r'Ley de los Impuestos Generales de Importaci[óo]n y de Exportaci[óo]n|\bLIGIE\b', 'LIGIE'),
 (r'Ley de Ingresos de la Federaci[óo]n para el [Ee]jercicio [Ff]iscal de 2027|\bLIF 2027\b', 'LIF2027'),
 (r'Ley de Ingresos de la Federaci[óo]n para el [Ee]jercicio [Ff]iscal de 2026|\bLIF 2026\b', 'LIF2026'),
 (r'Ley Federal del Trabajo|\bLFT\b', 'LFT'),
 (r'Reglamento de la Ley del Seguro Social en materia de Afiliaci[óo]n[^,;.]{0,90}|\bRACERF\b', 'RACERF'),
 (r'Ley del Seguro Social|\bLSS\b', 'LSS'),
 (r'Ley del Instituto del Fondo Nacional de la Vivienda para los Trabajadores|Ley del INFONAVIT|\bLINFONAVIT\b|\bLIFNVT\b', 'LINFONAVIT'),
 # other laws: recognized so their numbers are not misattributed
 (r'\b(?:Ley|C[óo]digo|Reglamento|Constituci[óo]n|Decreto|Acuerdo)\s+(?:de|del|de la|de los|General|Federal|Org[áa]nica|Pol[íi]tica|Nacional|para)\b[^,;]{0,80}?(?=[,;.)]|\s+y\s|$)', None),
 (r'\b(?:LIF|LCF|LFDC|RISAT|LFPIORPI|LGTDF|CPEUM|LIF|LISH|LFPRH|LIC|LMV|LFPCA|LGOAAC|CNPP|CPF|LIH|LFPC)\b', None),
]
SELF = r'(?:de|en|a)\s+(?:esta|este|la presente|el presente|la misma|dicha|dicho)\s+(?:Ley|C[óo]digo|Reglamento|ordenamiento|Resoluci[óo]n)|de la misma|del mismo'
DES_RE = [(re.compile(p), c) for p, c in DESIG]

NUM = r'\d{1,4}(?:o\.|º|°)?(?:\s?-\s?[A-ZÑ]{1,2}(?:-\d{1,2})?(?![a-záéíóú]))?(?:\s[a-z](?=\.-|\s+bis))?(?:\.?\s?-?\s?(?:Bis|BIS|bis|Ter|TER|Qu[áa]ter|QU[ÁA]TER|Quintus|QUINTUS|Quinquies|QUINQUIES|Sexies|SEXIES)\b)?'

def norm(n):
    n = n.replace('º', '').replace('°', '')
    n = re.sub(r'(\d)\s?o\.', r'\1', n)
    n = re.sub(r'\s*-\s*', '-', n)
    n = re.sub(r'\.(?=\s)', '', n)
    n = n.upper().replace('Á', 'A').strip(' .-')
    n = re.sub(r'\s+', ' ', n)
    return n

def clean_lines(code, f):
    lines = open(f'{SRC}/{f}.raw.txt', encoding='utf-8').read().replace('\f', '\n').split('\n')
    cnt = collections.Counter(l.strip() for l in lines if l.strip())
    pages = max(1, sum(1 for l in lines if re.match(r'^\s*(P[áa]gina\s+)?\d+\s+de\s+\d+\s*$', l)))
    rep = {l for l, c in cnt.items() if c > pages * 0.4 and len(l) > 14 and not re.search(r'(reformad|adicionad|derogad)', l)}
    out = []
    skip = 0
    for l in lines:
        s = l.strip()
        if skip:
            skip -= 1; continue
        if s.startswith('NOTA: Este documento constituye'):
            skip = 2; continue
        if s in rep or re.match(r'^(P[áa]gina\s+)?\d+\s+de\s+\d+$', s) or re.match(r'^[ÚU]ltima [Rr]eforma (publicada )?DOF', s):
            continue
        out.append(s)
    return out

NOTE = re.compile(r'^(?:(?:Primer|Segundo|Tercer|Cuarto|Quinto|Sexto|S[ée]ptimo|Octavo|Noveno|D[ée]cimo|[ÚU]ltimo|Pen[úu]ltimo|Antepen[úu]ltimo)\s+)?(?:P[áa]rrafo|P[áa]rrafos|Art[íi]culo|Fracci[óo]n|Fracciones|Inciso|Incisos|Apartado|Secci[óo]n|Cap[íi]tulo|T[íi]tulo|Denominaci[óo]n|Numeral|Numerales|Sub[íi]ndice|Regla|Reforma|Fe de erratas|Libro|Ep[íi]grafe|Tabla|Tarifa|Cuota|Cuotas|Concepto|Nota|Rubro)\b.*\b(?:reformad|adicionad|derogad|recorrid|DOF|aclarad)', re.I)
HEAD = re.compile(r'^(LIBRO|Libro|T[ÍI]TULO|T[íi]tulo|CAP[ÍI]TULO|Cap[íi]tulo|SECCI[ÓO]N|Secci[óo]n)\s+[\wÁÉÍÓÚ]+(?:\s+(?:BIS|Bis|TER|Ter))?\.?(?:\s*[-–—:.]\s*[A-ZÁÉÍÓÚ][^,;]*)?$')
ART = re.compile(r'^(?:Art[íi]culo|ART[ÍI]CULO)\s+(' + NUM + r')\s*(\.\s*-|\.|-)?\s*(?:\.-\s*)?(?=[A-ZÁÉÍÓÚÑ(“"¿]|$)(.*)$')
RULE = re.compile(r'^(\d{1,2}(?:\.\d{1,2}){1,4})\.$|^(\d{1,2}(?:\.\d{1,2}){2,4})\.\s+([A-ZÁÉÍÓÚÑ(“\"].*)$')
TRANS = re.compile(r'^(?:ART[ÍI]CULOS?\s+)?TRANSITORIOS?:?$|^Transitorios?$|^Art[íi]culos? [Tt]ransitorios?$')

def reflow(buf):
    paras, cur = [], ''
    i = 0
    while i < len(buf):
        s = buf[i]
        if not s:
            if cur: paras.append(cur); cur = ''
            i += 1; continue
        if re.match(r'^([IVXLC]+\.(-)?|[a-zñ]\)|\d+\.|[A-Z]\))$', s):
            # numeral alone: join with next non-empty
            j = i + 1
            while j < len(buf) and not buf[j]: j += 1
            if cur: paras.append(cur); cur = ''
            cur = s + ' ' + (buf[j] if j < len(buf) else '')
            i = j + 1; continue
        if NOTE.match(s) and len(s) < 260:
            if cur: paras.append(cur); cur = ''
            paras.append('§' + s)
            i += 1; continue
        if cur:
            if re.search(r'[.:;]$', cur) and re.match(r'^[A-ZÁÉÍÓÚÑ0-9IVX(“"]', s):
                paras.append(cur); cur = s
            else:
                cur = cur[:-1] + s if cur.endswith('-') and not cur.endswith(' -') and re.match(r'^[a-záéíóúñ]', s) else cur + ' ' + s
        else:
            cur = s
        i += 1
    if cur: paras.append(cur)
    return '\n'.join(paras)

def parse_law(code, f):
    L = clean_lines(code, f)
    items, cur, buf = [], None, []
    heads = {}
    order = ['libro', 'titulo', 'capitulo', 'seccion']
    started = False
    i = 0
    def flush():
        if cur is not None:
            cur['x'] = reflow(buf)
            items.append(cur)
    while i < len(L):
        s = L[i]
        if started and TRANS.match(s):
            break
        m = ART.match(s)
        if m and m.group(2) == '-' and (not m.group(3).strip() or (re.search(r'\d$', m.group(1).strip()) and re.match(r'^[A-ZÑ]{1,2}\b', m.group(3)))): m = None
        if m and not m.group(2) and not re.search(r'o\.$|º$|°$', m.group(1).strip()): m = None
        if m:
            started = True
            flush()
            num = m.group(1).strip()
            cur = {'n': num.strip(' .-'), 'k': norm(num), 'h': ' · '.join(heads[o] for o in order if o in heads)}
            buf = [m.group(3).strip()]
            i += 1; continue
        hm = HEAD.match(s)
        if hm and len(s) < 140 and not s.endswith(',') and not NOTE.match(s):
            lvl = {'l': 'libro', 't': 'titulo', 'c': 'capitulo', 's': 'seccion'}[unicodedata.normalize('NFD', hm.group(1))[0].lower()]
            j = i + 1
            while j < len(L) and not L[j]: j += 1
            name = s
            if j < len(L) and not ART.match(L[j]) and not HEAD.match(L[j]) and len(L[j]) < 160 and not NOTE.match(L[j]):
                name = s + ' — ' + L[j]; i = j
            parts = name.split(' — ', 1)
            w = parts[0].split()
            w = [w[0].capitalize()] + [x if re.fullmatch(r'[IVXLC]+|BIS|[IVXLC]+\.', x) else x.capitalize() for x in w[1:]]
            name = ' '.join(w).replace('Titulo', 'Título').replace('Capitulo', 'Capítulo').replace('Seccion', 'Sección')
            if len(parts) > 1:
                nm = parts[1]
                if nm.isupper(): nm = nm.capitalize()
                name += ' — ' + nm
            heads[lvl] = name
            for o in order[order.index(lvl) + 1:]: heads.pop(o, None)
            if started:
                buf.append('')
            i += 1; continue
        if started:
            buf.append(s)
        i += 1
    flush()
    # merge stray article starts that appear out of order (e.g. a table cell "Artículo 2o.-A." inside art. 1)
    def base(it):
        m = re.match(r'(\d+)(.*)', it['k']); return (int(m.group(1)), m.group(2))
    i = 0
    while i < len(items) - 1:
        if code.startswith('LIF') and i > 0 and base(items[i]) > base(items[i + 1]) and base(items[i - 1]) <= base(items[i + 1]):
            items[i - 1]['x'] += '\n' + 'Artículo ' + items[i]['n'] + '. ' + items[i]['x']; items.pop(i); continue
        i += 1
    # dedupe keys
    seen = collections.Counter()
    for it in items:
        seen[it['k']] += 1
        if seen[it['k']] > 1: it['k'] += f'~{seen[it["k"]]}'
    return items

REFLINE = re.compile(r'^(?:CFF|LISR|LIVA|LIEPS|LFD|LA|LCE|RCFF|RLISR|RLIVA|RLIEPS|RLA|RLCE|RMF|RGCE|LIGIE|LCF|RISAT|LFDC|LIF|LGTOC|LGSM|Ley|Reglamento|CCom|LISH|LFPIORPI|LSS|LFT|LINFONAVIT|Decreto|Reglamento)\b[\s\dA-Za-z\-\.,º°]*$')

def lis_accept(L):
    cands = []
    started = False
    for idx, s in enumerate(L):
        m = RULE.match(s)
        if m:
            if not started and not s.startswith('1.'): continue
            started = True
            t = tuple(int(x) for x in (m.group(1) or m.group(2)).split('.'))
            cands.append((idx, (t[0], t[1] if len(t) > 1 else 0, 1 if len(t) >= 4 else 0) + t[2:]))
    n = len(cands)
    best = [1] * n; prev = [-1] * n
    for i in range(n):
        for j in range(max(0, i - 400), i):
            if cands[j][1] < cands[i][1] and best[j] + 1 > best[i]:
                best[i] = best[j] + 1; prev[i] = j
    i = max(range(n), key=lambda k: best[k]) if n else -1
    acc = set()
    while i >= 0:
        acc.add(cands[i][0]); i = prev[i]
    import collections as _c
    cnt = _c.Counter(t for _, t in cands)
    for idx, t in cands:
        if cnt[t] == 1: acc.add(idx)
    return acc

def parse_rules(code, f):
    L = clean_lines(code, f)
    ACC = lis_accept(L)
    LASTACC = max(ACC) if ACC else 0
    items, cur, buf = [], None, []
    heads = {}
    started = False
    prevt = ()
    def flush():
        if cur is not None:
            # trailing reference line(s)
            refs = []
            while buf and (not buf[-1] or REFLINE.match(buf[-1]) and (re.search(r'\d', buf[-1]) or refs)):
                if buf[-1]: refs.insert(0, buf[-1])
                buf.pop()
            cur['x'] = reflow(buf)
            if refs: cur['r'] = ' '.join(refs)
            items.append(cur)
    i = 0
    while i < len(L):
        s = L[i]
        if started and TRANS.match(s) and i > LASTACC:
            flush(); cur = None; buf = []
            items.extend(parse_trans_rules(L[i + 1:]))
            break
        m = RULE.match(s)
        if m and i not in ACC: m = None
        if m:
            # title = trailing lines of buf that form the epigraph
            title = ''
            while buf and not buf[-1]: buf.pop()
            if buf and not REFLINE.match(buf[-1]) and len(buf[-1]) < 500:
                title = buf.pop()
                while buf and buf[-1] and re.match(r'^[a-záéíóúñ(]', title) and not re.search(r'[.:;,]$', buf[-1]) and len(title) + len(buf[-1]) < 230:
                    title = buf.pop() + ' ' + title
            started = True
            flush()
            num = m.group(1) or m.group(2)
            cur = {'n': num + '.', 'k': num, 't': title, 'h': ' · '.join(heads[o] for o in ['titulo', 'capitulo', 'seccion'] if o in heads)}
            buf = [m.group(3)] if m.group(3) else []
            i += 1; continue
        hm = re.match(r'^(T[íi]tulo|Cap[íi]tulo|Secci[óo]n)\s+\d+(\.\d+)*\.\s+\S', s)
        if hm and len(s) < 160:
            lvl = {'t': 'titulo', 'c': 'capitulo', 's': 'seccion'}[hm.group(1)[0].lower()]
            if started:
                # heading belongs before next rule; remove from buffer context
                pass
            heads[lvl] = s
            if lvl == 'titulo': heads.pop('capitulo', None); heads.pop('seccion', None)
            if lvl == 'capitulo': heads.pop('seccion', None)
            i += 1; continue
        buf.append(s)
        i += 1
    flush()
    seen = collections.Counter()
    for it in items:
        seen[it['k']] += 1
        if seen[it['k']] > 1: it['k'] += f'~{seen[it["k"]]}'
    return items

UNI = {'Primero':1,'Segundo':2,'Tercero':3,'Cuarto':4,'Quinto':5,'Sexto':6,'Séptimo':7,'Octavo':8,'Noveno':9}
DEC = {'Décimo':10,'Vigésimo':20,'Trigésimo':30,'Cuadragésimo':40,'Quincuagésimo':50}
TORD = re.compile(r'^((?:Décimo|Vigésimo|Trigésimo|Cuadragésimo|Quincuagésimo)(?:\s+(?:Primero|Segundo|Tercero|Cuarto|Quinto|Sexto|Séptimo|Octavo|Noveno))?|Primero|Segundo|Tercero|Cuarto|Quinto|Sexto|Séptimo|Octavo|Noveno|Único)\.\s*-?\s*(.*)$')
def ord_num(w):
    if w == 'Único': return 1
    p = w.split()
    return DEC.get(p[0], 0) + (UNI.get(p[1], 0) if len(p) > 1 else 0) if p[0] in DEC else UNI.get(p[0], 0)

def parse_trans_rules(L):
    # transitorios de RMF/RGCE: Primero., Segundo., ... Décimo Primero. (a veces partido en dos líneas)
    J = []
    for s in L:
        if J and J[-1] in DEC and TORD.match(J[-1] + ' ' + s): J[-1] = J[-1] + ' ' + s; continue
        if s in DEC and J and False: pass
        J.append(s)
    out, cur, buf, last = [], None, [], 0
    def fl():
        if cur is not None:
            while buf and not buf[-1]: buf.pop()
            cur['x'] = reflow(buf); out.append(cur)
    for s in J:
        if re.match(r'^(Atentamente|Ciudad de México, a)', s): break
        m = TORD.match(s)
        if m and ord_num(m.group(1)) == last + 1:
            fl(); last += 1
            cur = {'n': 'Transitorio ' + m.group(1), 'k': f'T{last}', 't': '', 'h': 'Transitorios'}
            buf = [m.group(2)]; continue
        if cur is not None: buf.append(s)
    fl()
    return out

# ---------------- citations ----------------
def find_desig(span, code, kind, parent):
    """return list of (pos_end_of_numbers_segment, target_code) in span"""
    hits = []
    for rx, c in DES_RE:
        for m in rx.finditer(span):
            hits.append((m.start(), m.end(), c))
    for m in re.finditer(SELF, span):
        hits.append((m.start(), m.end(), code))
    if kind in ('reg', 'decreto'):
        for m in re.finditer(r'\bde (?:la|esta) Ley\b(?! (?:del|de|General|Federal|Aduanera|Org))', span):
            hits.append((m.start(), m.end(), parent))
        for m in re.finditer(r'\bdel C[óo]digo\b(?! (?:Fiscal|de|Penal|Civil|Nacional))', span):
            hits.append((m.start(), m.end(), parent))
    if code == 'RGCE':
        for m in re.finditer(r'\bde la Ley\b(?! (?:del|de|General|Federal|Aduanera|Org))', span):
            hits.append((m.start(), m.end(), 'LA'))
    if code in ('CFF', 'CCom'):
        for m in re.finditer(r'\bde este C[óo]digo\b', span):
            hits.append((m.start(), m.end(), code))
    hits.sort(key=lambda h:(h[0], h[2] is None, -h[1]))
    # remove overlaps keep earliest/longest
    res, last = [], -1
    for h in hits:
        if h[0] >= last:
            res.append(h); last = h[1]
    return res

NUMRX = re.compile(r'(?<![\w.,/])(' + NUM + r')(?![\d%])')
BAD_BEFORE = re.compile(r'(?:numeral|numerales|inciso|incisos|punto|puntos|fracci[óo]n|apartado|regla|reglas|Anexo|Anexos|art[íi]culo transitorio|de|del|al|el|los|las|y|o)\s*$', re.I)

def cites_in_text(text, code, kind, parent, spans=None):
    out = set()
    spans = spans if spans is not None else []
    for m in re.finditer(r'\b[Aa]rt[íi]culos?\s+(?=\d)', text):
        st = m.end()
        span = text[st:st + 320]
        cut = re.search(r';|\.\s+[A-ZÁÉÍÓÚ]|\n|\.$', span)
        if cut: span = span[:cut.start()]
        des = find_desig(span, code, kind, parent)
        # numbers: only those not preceded by qualifier words (except first)
        nums = []
        for nm in NUMRX.finditer(span):
            before = span[:nm.start()]
            tail = before[-25:]
            if nm.start() > 0 and re.search(r'(numeral|numerales|inciso|incisos|punto|puntos|Anexo|Anexos|regla|reglas|transitorio|p[áa]rrafo)\s*$', tail, re.I):
                continue
            if re.search(r'\b(de|del)\s+(19|20)?$', tail):
                pass
            after = span[nm.end():nm.end() + 12]
            if re.match(r'\s*(de\s+(enero|febrero|marzo|abril|mayo|junio|julio|agosto|septiembre|octubre|noviembre|diciembre)|%|\s*por ciento|\s*a[ñn]os|\s*d[íi]as|\s*meses)', after):
                continue
            nums.append((nm.start(), nm.group(1)))
        if not nums: continue
        # assign numbers to designators
        di = 0
        for pos, n in nums:
            while di < len(des) and des[di][1] <= pos: di += 1
            tgt = des[di][2] if di < len(des) else (des[-1][2] if des and kind == 'x' else (code if kind in ('ley', 'reg') and not des else (parent if kind == 'decreto' and not des else None)))
            if di >= len(des) and des:
                tgt = None  # numbers after last designator: unknown
            if tgt in CODES:
                out.add((tgt, norm(n)))
                spans.append((st + pos, st + pos + len(n.rstrip(' .')), tgt, norm(n)))
    for m in re.finditer(r'\breglas?\s+((?:\d{1,2}(?:\.\d{1,2}){1,4}\.?(?:,\s*|\s+y\s+|\s+a\s+)?)+)(?:\s*,?\s*(?:de la |de las |de esta |de la presente )?(RMF|RGCE|Resoluci[óo]n Miscel[áa]nea Fiscal|Reglas Generales de Comercio Exterior))?', text):
        tgt = m.group(2)
        t = 'RMF' if tgt and ('RMF' in tgt or 'Miscel' in tgt) else 'RGCE' if tgt else (code if code in ('RMF', 'RGCE') else None)
        if not t: continue
        for rm in re.finditer(r'\d{1,2}(?:\.\d{1,2}){1,4}', m.group(1)):
            out.add((t, rm.group()))
            spans.append((m.start(1) + rm.start(), m.start(1) + rm.end(), t, rm.group()))
    return out

def cites_in_refline(r, code=None, spans=None):
    out = set()
    spans = spans if spans is not None else []
    cur = None
    alias = {'Ley': 'LA', 'Reglamento': 'RLA'} if code == 'RGCE' else ({'LIF': 'LIF2027'} if code == 'RMF' else {})
    for tm in re.finditer(r'[^,\s]+', r):
        tok = tm.group()
        if re.match(r'^[A-Za-z]+$', tok):
            cur = tok if tok in CODES else alias.get(tok)
            continue
        if cur:
            if cur in ('RMF', 'RGCE'):
                k = tok.rstrip('.')
                if re.match(r'^\d+(\.\d+)+$', k):
                    out.add((cur, k)); spans.append((tm.start(), tm.start() + len(k), cur, k))
            else:
                k = norm(tok)
                if re.match(r'^\d+(-[A-Z]{1,2})*$', k):
                    out.add((cur, k)); spans.append((tm.start(), tm.end(), cur, k))
    return out

ORD = {'Único':'U','Primero':'1','Segundo':'2','Tercero':'3','Cuarto':'4','Quinto':'5','Sexto':'6','Séptimo':'7','Octavo':'8','Noveno':'9','Décimo':'10'}
def parse_decree(code, f):
    raw = open(f'{SRC}/{f}.raw.txt', encoding='utf-8').read()
    last = [m.start() for m in re.finditer(r'DECRETO por el que', raw)][-1]
    head_end = raw.find('Artículo Primero', last)
    lines = clean_lines(code, f)
    # locate slice in cleaned lines
    txt = '\n'.join(lines)
    p = txt.rfind('Publicado en el Diario Oficial de la Federación el 13 de noviembre de 2026')
    st = txt.rfind('DECRETO por el que', 0, p) if p >= 0 else txt.rfind('DECRETO por el que')
    body = txt[st:].split('\n')
    items, cur, buf, trans = [], None, [], False
    def flush():
        if cur is not None:
            cur['x'] = reflow(buf); items.append(cur)
    for l in body:
        m = re.match(r'^Art[íi]culo (Único|Primero|Segundo|Tercero|Cuarto|Quinto|Sexto|S[ée]ptimo|Octavo|Noveno|D[ée]cimo)\.-\s*(.*)$', l)
        t = re.match(r'^Transitorios?$', l)
        u = re.match(r'^(Único|Primero|Segundo|Tercero|Cuarto|Quinto|Sexto)\.\s*-?\s*(.*)$', l) if trans else None
        if m:
            flush(); w = m.group(1).replace('é','e').replace('e','é') if 'ptimo' in m.group(1) or 'cimo' in m.group(1) else m.group(1)
            cur = {'n': 'Artículo ' + m.group(1), 'k': ORD.get(w, m.group(1)), 'h': 'Decreto DOF 13-11-2026'}; buf = [m.group(2)]; continue
        if t:
            flush(); trans = True; cur = None; buf = []; continue
        if u:
            flush(); cur = {'n': 'Transitorio ' + u.group(1), 'k': 'T' + ('1' if u.group(1) == 'Único' else ORD.get(u.group(1), u.group(1))), 'h': 'Transitorios del decreto'}; buf = [u.group(2)]; continue
        if re.match(r'^(Ciudad de México|En cumplimiento de lo dispuesto)', l):
            flush(); cur = None; buf = []; continue
        if cur is not None: buf.append(l)
    flush()
    return items

docs = []
allitems = {}
for code, f, name, group, kind, parent, url in DOCS:
    items = parse_rules(code, f) if kind == 'regla' else parse_decree(code, f) if kind == 'decreto' else parse_law(code, f)
    if code == 'LIGIE':
        for it in items:
            if it['k'] == '1':
                cut = it['x'].find('Sección I')
                it['x'] = it['x'][:4000].rsplit('\n', 1)[0] + '\n§[Tarifa arancelaria omitida en esta app: consulta el PDF oficial.]'
    raw = open(f'{SRC}/{f}.raw.txt', encoding='utf-8').read()[:3000]
    rm = re.search(r'[ÚU]ltima reforma (?:publicada )?(?:DOF )?\s*(\d[\d\-]+)', raw, re.I)
    reform = rm.group(1) if rm else ''
    if code == 'RMF': reform = 'Compilado 3a. RM (DOF 02-10-2026)'
    if kind == 'decreto': reform = '13-11-2026 · vigente desde 01-01-2027'
    if code == 'LIF2027': reform = '13-11-2026 · vigente en 2027'
    if code == 'LIF2026' and not reform: reform = 'vigente en 2026'
    if code == 'RGCE': reform = 'Compilado 2a. RM'
    if OVR.get(code, {}).get('reform'): reform = OVR[code]['reform']
    docs.append({'code': code, 'name': name, 'group': group, 'kind': kind, 'parent': parent, 'url': url, 'reform': reform, 'count': len(items)})
    allitems[code] = items

keys = {c: {it['k'] for it in its} for c, its in allitems.items()}
def resolve(t, k):
    if k in keys[t]: return k
    if t in ('RMF', 'RGCE'):
        return k if k in keys[t] else None
    return None

refs = {}
nref = 0
kinds = {d['code']: (d['kind'], d['parent']) for d in docs}
for code, its in allitems.items():
    kind, parent = kinds[code]
    for it in its:
        sx, sr = [], []
        c = set(cites_in_text(it['x'], code, kind, parent, sx))
        if it.get('r'): c |= cites_in_refline(it['r'], code, sr)
        for key, sp in (('l', sx), ('lr', sr)):
            ok, last = [], -1
            for a, b, t, k in sorted(sp):
                rk = resolve(t, k)
                if rk and a >= last and not (t == code and rk == it['k']):
                    ok.append([a, b - a, f'{t}|{rk}']); last = b
            if ok: it[key] = ok
        out = []
        for t, k in sorted(c):
            rk = resolve(t, k)
            if rk and not (t == code and rk == it['k']):
                out.append(f'{t}|{rk}')
        if out:
            refs[f'{code}|{it["k"]}'] = out; nref += len(out)

for d in docs:
    json.dump({**d, 'items': allitems[d['code']]}, open(f'{OUT}/{d["code"]}.json', 'w'), ensure_ascii=False, separators=(',', ':'))
json.dump(docs, open(f'{OUT}/index.json', 'w'), ensure_ascii=False, separators=(',', ':'))
json.dump(refs, open(f'{OUT}/refs.json', 'w'), ensure_ascii=False, separators=(',', ':'))
for d in docs: print(d['code'], d['count'], d['reform'])
print('refs', nref)
