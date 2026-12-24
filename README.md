# Leyes fiscales y comerciales correlacionadas · Conta Noemí

Página pública en leyes.contanoemi.mx. Cloudflare Pages la publica desde este repositorio.

- `index.html` y `data/`: la app (sin paso de compilación).
- `.github/workflows/actualizar.yml`: cada día hábil actualiza `data/indicadores.json` y `data/monedas.json` desde Banxico; al guardar el cambio, Cloudflare vuelve a publicar la página.
- UMA, salarios mínimos y UMI se capturan a mano en `tools/valores_anuales.json` cuando salen los valores del año.
- `tools/vigilar_reformas.py`: revisa cada día hábil el índice de leyes y reglamentos de la Cámara de Diputados y la página de RMF/RGCE del SAT. Si hay una reforma que no está en la app, la muestra como aviso en la página (`data/avisos.json`) y abre un *issue* en GitHub, que llega por correo.
