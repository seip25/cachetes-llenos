# Cachetes llenos

Un cuento jugable en 3D y primera persona. Sos Canela, una ardilla que tiene 15 minutos para llenar la despensa, encontrar a su hermanito Pipo y traer la bellota dorada antes de la primera nevada.

Es un solo nivel con cinco capítulos, escenas de libro de cuentos y una narradora que también habla mientras jugás. El avance se guarda por capítulo.

## Cómo se juega

| | Computadora | Celular |
|---|---|---|
| Moverse | WASD o flechas | Palanca |
| Mirar | Mouse | Dedo, giroscopio, inclinación o botones |
| Saltar | Espacio | Botón Saltar |
| Correr | Shift | Botón Correr |

El juego detecta si estás en un celular. En **Ajustes** podés cambiar los controles, la sensibilidad, los gráficos, la voz, la música y los subtítulos.

## Instalarlo como app

El juego es una PWA: se instala y después abre sin conexión. Necesita servirse por HTTPS o desde `localhost`.

Con GitHub Pages: **Settings → Pages → Deploy from a branch → `main` / `/ (root)`**. Al abrir esa dirección:

- Android y computadora: botón **Instalar** del menú del juego, o el del navegador.
- iPhone y iPad: Safari → Compartir → **Agregar a inicio**. Así también queda a pantalla completa.

Para probarlo en tu computadora:

```bash
python3 -m http.server 8000
```

y abrí `http://localhost:8000`.

## Archivos

- `index.html`: el juego completo, sin compilación. Three.js se carga desde un CDN.
- `manifest.json`, `sw.js`, `iconos/`: la app instalable. Al publicar cambios, subí el número de `VERSION` en `sw.js`.
- `audio/`: la voz de la narradora, una pista por línea.
- `tools/guion.json` y `tools/voces.py`: el guion y el programa que graba las voces. Si cambiás un texto, cambialo también en `index.html`.

## Créditos

- [Three.js](https://threejs.org) r160, licencia MIT.
- Voz sintética: modelo `es_MX-claude-high` de [Piper](https://github.com/rhasspy/piper), Apache 2.0.
- Música y efectos: generados por el propio juego.
