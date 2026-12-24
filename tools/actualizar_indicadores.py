#!/usr/bin/env python3
"""Actualiza data/indicadores.json de la app de leyes.

Uso: python3 actualizar_indicadores.py RUTA/indicadores.json [RUTA/valores_anuales.json]
Si indicadores.json no existe, lo arma desde cero (FIX desde 2000) con los valores anuales.
- Tipo de cambio FIX: Banxico, tabla histórica pública (tipCamIHAction.do).
- INPC: Banxico SIE, cuadro CP154 exportado a XLSX (fuente INEGI).
UMA, salarios mínimos y UMI se editan a mano en el mismo JSON (cambian una vez al año).
Requiere: curl, pandas, openpyxl. Necesita acceso a www.banxico.org.mx.
"""
import re, sys, json, subprocess, datetime, tempfile, warnings
warnings.filterwarnings('ignore')

def curl(args):
    return subprocess.run(['curl', '-sS', '-m', '180', *args], capture_output=True, check=True).stdout

def fix_rows(a, b):
    html = curl(['https://www.banxico.org.mx/tipcamb/tipCamIHAction.do',
                 '--data-urlencode', 'idioma=sp', '--data-urlencode', f'fechaInicial={a}',
                 '--data-urlencode', f'fechaFinal={b}', '--data-urlencode', 'salida=HTML']).decode('latin-1')
    v = [x.strip() for x in re.findall(r'<td class="renglon(?:Par|Non)"[^>]*>(.*?)</td>', html, re.S)]
    n = len(v) // 4
    num = lambda s: float(s) if re.match(r'^\d+\.\d+$', s) else None
    out = {}
    for r in zip(*[v[i*n:(i+1)*n] for i in range(4)]):
        d = datetime.datetime.strptime(r[0], '%d/%m/%Y').date().isoformat()
        out[d] = [num(r[1]), num(r[2]), num(r[3])]
    return out

def inpc_series():
    import pandas as pd
    t0 = int(datetime.datetime(2003, 1, 1, 6).timestamp() * 1000)
    t1 = int(datetime.datetime.now().timestamp() * 1000)
    url = ('https://www.banxico.org.mx/SieInternet/consultarDirectorioInternetAction.do?sector=8&accion=consultarCuadro'
           f'&idCuadro=CP154&locale=es&formatoXLS.x=1&fechaInicio={t0}&fechaFin={t1}')
    with tempfile.NamedTemporaryFile(suffix='.xlsx') as f:
        f.write(curl(['-L', url])); f.flush()
        df = pd.read_excel(f.name, header=None)
    M = {'Ene':1,'Feb':2,'Mar':3,'Abr':4,'May':5,'Jun':6,'Jul':7,'Ago':8,'Sep':9,'Oct':10,'Nov':11,'Dic':12}
    hdr_row = next(i for i in range(len(df)) if str(df.iloc[i, 2]).startswith('Ene '))
    val_row = next(i for i in range(len(df)) if 'Precios al Consumidor (INPC)' in str(df.iloc[i, 1]))
    out = []
    for h, v in zip(df.iloc[hdr_row, 2:], df.iloc[val_row, 2:]):
        if isinstance(h, str) and h[:3] in M and v == v:
            out.append([f'{h[4:]}-{M[h[:3]]:02d}', round(float(v), 3)])
    return out

def main(path, base=None):
    import os
    D = json.load(open(path, encoding='utf-8')) if os.path.exists(path) else {'fix': [], 'inpc': []}
    if base:
        D.update(json.load(open(base, encoding='utf-8')))
    fx = dict((d, v) for d, v in D['fix'])
    last = max(fx) if fx else '2000-01-01'
    start = (datetime.date.fromisoformat(last) - datetime.timedelta(days=15))
    today = datetime.date.today()
    for y in range(start.year, today.year + 1):
        a = max(start, datetime.date(y, 1, 1)); b = min(today, datetime.date(y, 12, 31))
        fx.update(fix_rows(a.strftime('%d/%m/%Y'), b.strftime('%d/%m/%Y')))
    D['fix'] = sorted([d, v] for d, v in fx.items())
    new_inpc = inpc_series()
    if len(new_inpc) >= len(D['inpc']) - 2:  # sanity: never shrink the series
        D['inpc'] = new_inpc
    D['actualizado'] = datetime.datetime.now().strftime('%Y-%m-%d %H:%M')
    json.dump(D, open(path, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print('FIX hasta', D['fix'][-1][0], '| INPC hasta', D['inpc'][-1][0])

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
