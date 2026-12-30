#!/usr/bin/env python3
"""Revisa si hay reformas publicadas que todavía no están cargadas en la app.

Uso: python3 tools/vigilar_reformas.py
Lee data/index.json (lo cargado en la app) y compara con:
- Cámara de Diputados: índice de leyes federales y de reglamentos (fecha de última reforma DOF).
- SAT: página de Normatividad RMF/RGCE (compilados y año vigente).
Escribe data/avisos.json con los avisos activos. Un aviso se quita solo cuando la app se actualiza.
Requiere curl.
"""
import re, json, html, subprocess, datetime, os, sys

ORD = {'primera': 1, 'segunda': 2, 'tercera': 3, 'cuarta': 4, 'quinta': 5, 'sexta': 6, 'septima': 7, 'séptima': 7,
       'octava': 8, 'novena': 9, 'decima': 10, 'décima': 10}

def get(url, enc='utf-8'):
    r = subprocess.run(['curl', '-sSL', '-m', '120', '-A', 'Mozilla/5.0', url], capture_output=True, check=True)
    return r.stdout.decode(enc, 'replace')

def fecha(s):
    m = re.search(r'(\d{2})[-/](\d{2})[-/](\d{4})', s or '')
    return datetime.date(int(m.group(3)), int(m.group(2)), int(m.group(1))) if m else None

def indice_diputados(url):
    """nombre de PDF -> (fecha de última reforma DOF, nombre del ordenamiento)"""
    s = get(url, 'latin-1')
    out = {}
    for row in re.split(r'(?i)<tr', s):
        pdfs = re.findall(r'href="(?:\.\./)?(?:pdf|regley)/([^"/]+\.pdf)"', row)
        if not pdfs:
            continue
        txt = re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', row)))
        fechas = [fecha(f) for f in re.findall(r'DOF\s+\d{2}/\d{2}/\d{4}', txt)]
        fechas = [f for f in fechas if f]
        if not fechas:
            continue
        nombre = re.sub(r'^\s*\d+\s*', '', txt.split('DOF')[0]).strip()
        for p in pdfs:
            out.setdefault(p, (max(fechas), nombre))
    return out

def num_mod(nombre):
    n = nombre.lower()
    m = re.search(r'(\d+)\s*(?:ra|da|ta|a|va|na|ma)\b|(\d+)(?:ra|da|ta|a|va|na|ma)rm', n)
    if m:
        return int(m.group(1) or m.group(2))
    for w, v in ORD.items():
        if w in n:
            return v
    return 0

def main():
    idx = json.load(open('data/index.json', encoding='utf-8'))
    laws = idx['laws'] if isinstance(idx, dict) else idx
    base_path = 'tools/base_reformas.json'
    base = json.load(open(base_path, encoding='utf-8')) if os.path.exists(base_path) else {}
    avisos = []
    errores = []
    hoy = datetime.date.today().isoformat()

    # 1) Diputados: leyes y reglamentos
    ind = {}
    for u in ('https://www.diputados.gob.mx/LeyesBiblio/index.htm', 'https://www.diputados.gob.mx/LeyesBiblio/regla.htm'):
        try:
            ind.update(indice_diputados(u))
        except Exception as e:
            errores.append(f'No se pudo leer {u}: {e}')
    for d in laws:
        url = d.get('url', '')
        if 'diputados.gob.mx' not in url or d.get('kind') == 'decreto':
            continue
        pdf = url.rsplit('/', 1)[-1]
        if pdf not in ind:
            continue
        pub, nombre = ind[pdf]
        cargada = fecha(d.get('reform'))
        if cargada is None:  # sin fecha en la app: se toma la del primer día que se revisa
            b = base.get(d['code'])
            if not b:
                base[d['code']] = pub.isoformat()
                continue
            cargada = datetime.date.fromisoformat(b)
        if pub > cargada:
            avisos.append({'id': f"{d['code']}-{pub.isoformat()}", 'code': d['code'], 'nombre': d['name'],
                           'tipo': 'reforma',
                           'mensaje': f"{d['name']}: hay una publicación en el DOF del {pub.strftime('%d/%m/%Y')} que la Cámara de Diputados todavía no integra al texto vigente (la app tiene el texto con reforma del {cargada.strftime('%d/%m/%Y')}). Se cargará sola en cuanto la Cámara lo publique.",
                           'url': url})

    # 2) SAT: RMF y RGCE
    try:
        portada = get('https://www.sat.gob.mx/minisitio/NormatividadRMFyRGCE/index.html')
        m = re.search(r'url=normatividad_rmf_rgce(\d{4})\.html', portada)
        anio = int(m.group(1)) if m else None
        pagina = get(f'https://www.sat.gob.mx/minisitio/NormatividadRMFyRGCE/normatividad_rmf_rgce{anio}.html') if anio else ''
        for code, carpeta in (('RMF', 'rmf'), ('RGCE', 'rgce')):
            d = next((x for x in laws if x['code'] == code), None)
            if not d:
                continue
            m2 = re.search(r'documentos(\d{4})', d.get('url', '')) or re.search(r'(20\d\d)', d.get('name', ''))
            anio_app = int(m2.group(1)) if m2 else None
            if anio and anio_app and anio > anio_app:
                avisos.append({'id': f'{code}-{anio}', 'code': code, 'nombre': d['name'], 'tipo': 'nueva',
                               'mensaje': f"El SAT ya publicó la {code} para {anio}; en la app está la de {anio_app}. La carga del año nuevo hay que pedírsela a Claude.",
                               'url': f'https://www.sat.gob.mx/minisitio/NormatividadRMFyRGCE/normatividad_rmf_rgce{anio}.html'})
                continue
            if anio and anio_app and anio_app > anio:
                continue
            comp = sorted(set(re.findall(rf'href="(documentos{anio}/{carpeta}/compiladas/[^"]+\.pdf)"', pagina)))
            comp = [c for c in comp if 'anexo' not in c.lower()]
            if not comp:
                continue
            nueva = max(comp, key=lambda c: num_mod(c.rsplit('/', 1)[-1]))
            cargado = 'dof' if 'dof.gob.mx' in d['url'] else d['url'].rsplit('/', 1)[-1]
            if num_mod(nueva.rsplit('/', 1)[-1]) > num_mod(cargado):
                n = num_mod(nueva.rsplit('/', 1)[-1])
                avisos.append({'id': f'{code}-{anio}-RM{n}', 'code': code, 'nombre': d['name'], 'tipo': 'modificacion',
                               'mensaje': f"El SAT publicó el compilado de la {n}a. resolución de modificaciones a la {code} {anio}; en la app está la {num_mod(cargado)}a.",
                               'url': 'https://www.sat.gob.mx/minisitio/NormatividadRMFyRGCE/' + nueva})
    except Exception as e:
        errores.append(f'No se pudo revisar el SAT: {e}')

    prev = json.load(open('data/avisos.json', encoding='utf-8')) if os.path.exists('data/avisos.json') else {}
    desde = {a['id']: a.get('detectado', hoy) for a in prev.get('avisos', [])}
    for a in avisos:
        a['detectado'] = desde.get(a['id'], hoy)
    json.dump({'revisado': datetime.datetime.now().strftime('%Y-%m-%d %H:%M'), 'avisos': avisos, 'errores': errores},
              open('data/avisos.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    json.dump(base, open(base_path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    nuevos = [a for a in avisos if a['id'] not in desde]
    with open('nuevos_avisos.md', 'w', encoding='utf-8') as f:
        for a in nuevos:
            f.write(f"- **{a['code']}**: {a['mensaje']} [Ver fuente]({a['url']})\n")
    print(f'{len(avisos)} avisos activos, {len(nuevos)} nuevos, {len(errores)} errores')
    for a in avisos:
        print(' -', a['mensaje'])
    for e in errores:
        print(' !', e)

if __name__ == '__main__':
    main()
