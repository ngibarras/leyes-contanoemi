#!/usr/bin/env python3
"""Actualiza data/monedas.json: tipos de cambio de otras monedas respecto al peso (Banxico).

Uso: python3 actualizar_monedas.py RUTA/monedas.json
- Euro, libra, yen y yuan: Banxico SIE cuadro CF307 (canasta del DEG, diaria).
- Dólar canadiense: Banxico, serie SF60632 (consulta diaria, día por día).
Banxico publica estas cotizaciones con fines informativos, sin carácter oficial.
Si el archivo no existe, arma la historia desde 2024. Requiere curl, pandas, openpyxl.
"""
import sys, os, json, datetime, subprocess, tempfile, warnings, time
warnings.filterwarnings('ignore')
COLS = ['EUR', 'GBP', 'JPY', 'CNY', 'CAD']
NAMES = {'Euro': 'EUR', 'Libra esterlina': 'GBP', 'Yen japonés': 'JPY', 'Yuan chino': 'CNY'}

def curl(args):
    return subprocess.run(['curl', '-sS', '-m', '120', *args], capture_output=True, check=True).stdout

def cf307(a, b):
    import pandas as pd
    t0 = int(datetime.datetime(a.year, a.month, a.day, 6).timestamp() * 1000)
    t1 = int(datetime.datetime(b.year, b.month, b.day, 23).timestamp() * 1000)
    url = ('https://www.banxico.org.mx/SieInternet/consultarDirectorioInternetAction.do?sector=6&accion=consultarCuadro'
           f'&idCuadro=CF307&locale=es&formatoXLS.x=1&fechaInicio={t0}&fechaFin={t1}')
    with tempfile.NamedTemporaryFile(suffix='.xlsx') as f:
        f.write(curl(['-L', url])); f.flush()
        df = pd.read_excel(f.name, header=None)
    hdr = next(i for i in range(len(df)) if str(df.iloc[i, 2]).count('/') == 2)
    out = {}
    for i in range(hdr + 1, len(df)):
        lab = str(df.iloc[i, 1]).replace(' ', '').replace(' ', '').replace('●', '').strip()
        if lab not in NAMES: continue
        for j in range(2, df.shape[1]):
            h, v = df.iloc[hdr, j], df.iloc[i, j]
            if isinstance(h, str) and h.count('/') == 2:
                try: v = float(v)
                except: continue
                if v != v: continue
                d = datetime.datetime.strptime(h, '%d/%m/%Y').date().isoformat()
                out.setdefault(d, {})[NAMES[lab]] = v
    return out

def cad(d):
    r = curl(['https://www.banxico.org.mx/tipcamb/datosieajax?accion=dato&idSeries=SF46410,SF46406,SF60632&decimales=4,4,4&fecha=' + d.strftime('%d/%m/%Y')])
    try:
        m = json.loads(r)['body'][2]
        return float(m['mensaje']) if m.get('exito') else None
    except Exception:
        return None

def main(path):
    D = json.load(open(path, encoding='utf-8')) if os.path.exists(path) else {'cols': COLS, 'rows': []}
    if not D.get('rows'): D = {'cols': COLS, 'rows': []}
    rows = {r[0]: dict(zip(COLS, r[1:])) for r in D['rows']}
    today = datetime.date.today()
    start = (datetime.date.fromisoformat(max(rows)) - datetime.timedelta(days=10)) if rows else datetime.date(2024, 1, 1)
    for y in range(start.year, today.year + 1):
        a = max(start, datetime.date(y, 1, 1)); b = min(today, datetime.date(y, 12, 31))
        for d, v in cf307(a, b).items():
            rows.setdefault(d, {}).update(v)
    for d in sorted(rows):
        if d >= start.isoformat() and rows[d].get('CAD') is None:
            v = cad(datetime.date.fromisoformat(d))
            if v: rows[d]['CAD'] = v
            time.sleep(0.15)
    D['cols'] = COLS
    D['rows'] = [[d] + [rows[d].get(c) for c in COLS] for d in sorted(rows)]
    D['actualizado'] = datetime.datetime.now().strftime('%Y-%m-%d %H:%M')
    json.dump(D, open(path, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print('Monedas hasta', D['rows'][-1][0], D['rows'][-1][1:])

if __name__ == '__main__':
    main(sys.argv[1])
