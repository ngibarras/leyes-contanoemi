#!/usr/bin/env python3
"""Carga sola la versión oficial más reciente de las leyes, reglamentos, RMF y RGCE.

Uso: python3 tools/actualizar_leyes.py
- Cámara de Diputados: revisa si cambió cada PDF (ETag, fecha y tamaño). Si cambió, lo baja,
  saca el texto con pdftotext y, si el texto es distinto, lo reemplaza en fuentes/txt.
- SAT: si hay un compilado de la RMF o de las RGCE más nuevo que el cargado, lo baja.
- Si algo cambió, reconstruye data/*.json con tools/construir_leyes.py y revisa que no falten
  artículos (al menos 90 % de los que había). Si la revisión falla, no toca la app.
Escribe cargas.md (lo que se cargó) y fallas.md (lo que no se pudo cargar) para el aviso.
Requiere curl y pdftotext (poppler-utils).
"""
import re, os, sys, json, subprocess, tempfile, shutil, datetime

SAT = 'https://www.sat.gob.mx/minisitio/NormatividadRMFyRGCE/'
ORD = {'primera': 1, 'segunda': 2, 'tercera': 3, 'cuarta': 4, 'quinta': 5, 'sexta': 6, 'septima': 7, 'séptima': 7,
       'octava': 8, 'novena': 9, 'decima': 10, 'décima': 10}

def sh(*a, **k):
    return subprocess.run(list(a), capture_output=True, check=True, **k).stdout

def head(url):
    h = sh('curl', '-sSI', '-L', '-m', '60', '-A', 'Mozilla/5.0', url).decode('latin-1').lower()
    g = lambda n: (re.findall(rf'^{n}:\s*(.+?)\s*$', h, re.M) or [''])[-1]
    return {'etag': g('etag'), 'lm': g('last-modified'), 'len': g('content-length')}

def texto(url):
    with tempfile.TemporaryDirectory() as t:
        p = os.path.join(t, 'f.pdf')
        sh('curl', '-sSL', '-m', '600', '-A', 'Mozilla/5.0', '-o', p, url)
        if os.path.getsize(p) < 10000:
            raise RuntimeError('archivo demasiado chico')
        return sh('pdftotext', '-raw', p, '-').decode('utf-8', 'replace')

def ref_date(raw):
    m = re.search(r'[ÚU]ltima reforma (?:publicada )?(?:DOF )?\s*(\d[\d\-]+)', raw[:3000], re.I)
    return m.group(1) if m else ''

def num_mod(nombre):
    n = nombre.lower()
    m = re.search(r'(\d+)\s*(?:ra|da|ta|a|va|na|ma)(?:rm|_|\b)', n)
    if m:
        return int(m.group(1))
    return next((v for w, v in ORD.items() if w in n), 0)

def docs_parser():
    s = open('tools/construir_leyes.py', encoding='utf-8').read()
    return re.findall(r"\('(\w+)','([^']+)','[^']*','[^']*','(\w+)',(?:None|'\w+'),\w+\+'([^']+)'\)", s)

def norm(t):
    return re.sub(r'\s+', ' ', t).strip()

def main():
    estado_p, fuentes_p = 'tools/estado_fuentes.json', 'tools/fuentes.json'
    estado = json.load(open(estado_p, encoding='utf-8')) if os.path.exists(estado_p) else {}
    fuentes = json.load(open(fuentes_p, encoding='utf-8')) if os.path.exists(fuentes_p) else {}
    idx = {d['code']: d for d in json.load(open('data/index.json', encoding='utf-8'))}
    cambios, fallas, respaldo = [], [], {}
    primera_vez = not estado

    # 1) Cámara de Diputados
    vistos = set()
    for code, f, kind, ruta in docs_parser():
        if kind == 'decreto' or kind == 'regla' or f in vistos:
            continue
        vistos.add(f)
        url = 'https://www.diputados.gob.mx/LeyesBiblio/' + ruta
        try:
            h = head(url)
        except Exception as e:
            fallas.append(f'{code}: no se pudo revisar ({e})'); continue
        if primera_vez or not h['etag'] and not h['lm']:
            estado[f] = h; continue
        if estado.get(f) == h:
            continue
        try:
            nuevo = texto(url)
        except Exception as e:
            fallas.append(f'{code}: cambió el PDF pero no se pudo bajar ({e})'); continue
        p = f'fuentes/txt/{f}.raw.txt'
        viejo = open(p, encoding='utf-8').read() if os.path.exists(p) else ''
        estado[f] = h
        if norm(nuevo) == norm(viejo):
            continue
        respaldo[p] = viejo
        open(p, 'w', encoding='utf-8').write(nuevo)
        cambios.append((code, f'{idx.get(code, {}).get("name", code)}: texto actualizado por la Cámara de Diputados '
                              f'(última reforma DOF {ref_date(nuevo) or "sin fecha"}; antes {ref_date(viejo) or "sin fecha"}).'))

    # 2) SAT: compilados de RMF y RGCE
    try:
        portada = sh('curl', '-sSL', '-m', '120', SAT + 'index.html').decode('utf-8', 'replace')
        anio = re.search(r'url=normatividad_rmf_rgce(\d{4})\.html', portada).group(1)
        pag = sh('curl', '-sSL', '-m', '120', SAT + f'normatividad_rmf_rgce{anio}.html').decode('utf-8', 'replace')
        for code, carpeta, titulo, etiqueta in (('RMF', 'rmf', 'Resolución Miscelánea Fiscal', 'RM'),
                                                ('RGCE', 'rgce', 'Reglas Generales de Comercio Exterior', 'RM')):
            actual = fuentes.get(code, {}).get('url') or idx[code]['url']
            m = re.search(r'documentos(\d{4})', actual) or re.search(r'(20\d\d)', fuentes.get(code, {}).get('name') or idx[code]['name'])
            if m and m.group(1) != anio:
                continue  # año distinto: la carga inicial del año la hace Claude
            if 'dof.gob.mx' in actual:
                actual = 'dof'  # cargada del DOF: cualquier compilado del año es más nuevo
            comp = sorted(set(re.findall(rf'href="(documentos{anio}/{carpeta}/compiladas/[^"]+\.pdf)"', pag)))
            comp = [c for c in comp if 'anexo' not in c.lower()]
            if not comp:
                continue
            nueva = max(comp, key=lambda c: num_mod(c.rsplit('/', 1)[-1]))
            n_new, n_old = num_mod(nueva.rsplit('/', 1)[-1]), num_mod(actual.rsplit('/', 1)[-1])
            if n_new <= n_old:
                continue
            try:
                nuevo = texto(SAT + nueva)
            except Exception as e:
                fallas.append(f'{code}: hay compilado nuevo pero no se pudo bajar ({e})'); continue
            p = f'fuentes/txt/{code}.raw.txt'
            respaldo[p] = open(p, encoding='utf-8').read()
            open(p, 'w', encoding='utf-8').write(nuevo)
            fuentes[code] = {'url': SAT + nueva,
                             'name': f'{titulo} {anio} ({"compiladas" if code == "RGCE" else "compilada"} a la {n_new}a. modificación)',
                             'reform': f'Compilado {n_new}a. {etiqueta}'}
            cambios.append((code, f'{titulo} {anio}: se cargó el compilado de la {n_new}a. resolución de modificaciones (antes la {n_old}a.).'))
    except Exception as e:
        fallas.append(f'SAT: no se pudo revisar ({e})')

    # 3) Reconstruir y revisar
    if cambios:
        fuentes_antes = open(fuentes_p, encoding='utf-8').read() if os.path.exists(fuentes_p) else None
        json.dump(fuentes, open(fuentes_p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        tmp = tempfile.mkdtemp()
        env = dict(os.environ, LEYES_SRC='fuentes/txt', LEYES_OUT=tmp, LEYES_FUENTES=fuentes_p)
        ok, motivo = True, ''
        try:
            subprocess.run([sys.executable, 'tools/construir_leyes.py'], env=env, check=True, capture_output=True)
            new = {d['code']: d for d in json.load(open(f'{tmp}/index.json', encoding='utf-8'))}
            for c, d in idx.items():
                if c not in new or new[c]['count'] < 0.9 * d['count']:
                    ok, motivo = False, f'{c} quedó con {new.get(c, {}).get("count", 0)} artículos (antes {d["count"]})'; break
            rn = sum(len(v) for v in json.load(open(f'{tmp}/refs.json', encoding='utf-8')).values())
            ro = sum(len(v) for v in json.load(open('data/refs.json', encoding='utf-8')).values())
            if ok and rn < 0.9 * ro:
                ok, motivo = False, f'las citas bajaron de {ro} a {rn}'
        except subprocess.CalledProcessError as e:
            ok, motivo = False, 'error al procesar: ' + e.stderr.decode('utf-8', 'replace')[-300:]
        if ok:
            for fn in os.listdir(tmp):
                shutil.copy(os.path.join(tmp, fn), os.path.join('data', fn))
        else:
            for p, t in respaldo.items():
                open(p, 'w', encoding='utf-8').write(t)
            if fuentes_antes is None:
                os.remove(fuentes_p)
            else:
                open(fuentes_p, 'w', encoding='utf-8').write(fuentes_antes)
            fallas.append('No se cargó: ' + '; '.join(m for _, m in cambios) + f' — la revisión falló ({motivo}).')
            cambios = []
        shutil.rmtree(tmp, ignore_errors=True)

    json.dump(estado, open(estado_p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    with open('cargas.md', 'w', encoding='utf-8') as f:
        for c, m in cambios:
            f.write(f'- **{c}**: {m}\n')
    with open('fallas.md', 'w', encoding='utf-8') as f:
        for m in fallas:
            f.write(f'- {m}\n')
    print(f'{len(cambios)} cargas, {len(fallas)} fallas' + (' (primera revisión: solo se guardó el estado)' if primera_vez else ''))
    for c, m in cambios:
        print(' +', m)
    for m in fallas:
        print(' !', m)

if __name__ == '__main__':
    main()
