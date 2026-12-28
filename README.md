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
| Trepar | Correr contra un tronco | Correr contra un tronco |
| Olfatear (desde el capítulo 2) | E o un clic | Botón de la nariz |
| Planear (desde el capítulo 4) | Mantener Espacio en el aire | Mantener Saltar en el aire |

En el tronco, avanzar sube, retroceder baja y Saltar te suelta. Las ramas se caminan, y de un árbol se puede saltar a otro. Arriba no llegan los gatos, pero mandan los halcones: para esquivarlos, dale la vuelta al tronco o metete entre las hojas de la punta.

**Olfato.** Se prende y se apaga con el mismo botón. El bosque queda en gris y aparecen las huellas de Pipo, una cinta de olor que lleva a lo que buscás, el olor de los gatos y las nueces enterradas, que de otra forma no se ven.

**Planeo.** En la mitad del capítulo 4 los gatos y las águilas encierran a Canela en un árbol, y ahí aprende a planear. Hay que esperar el "¡AHORA!", saltar y no soltar. Después puede planear siempre que esté en el aire. Si no salta a tiempo, el águila vuelve a intentarlo y no se pierde ninguna vida.

El juego detecta si estás en un celular. En **Ajustes** podés cambiar los controles, la sensibilidad, los gráficos, la voz, la música y los subtítulos.

### Historia leída

Para mirar y escuchar: Canela recorre el cuento sola y la abuela lo narra de principio a fin. Además de las líneas del cuento, comenta lo que va pasando y, cuando hay unos segundos callados, cuenta algo más. No repite un cuentito hasta que pasan cinco minutos, y si está por empezar una escena, Canela espera a que termine la frase.

La abuela sabe decir los nombres de `NOMBRES`, en `index.html`. Con cualquier otro dice "mi amor" y el nombre aparece escrito. Para sumar uno: `python tools/voces.py CARPETA_DE_TRABAJO --nombre Sofía,Mateo` (con placa de video), y agregarlo a `NOMBRES` y a `tools/nombres.json`. En el diálogo se puede elegir que los comentarios los lea la voz del navegador, que dice cualquier nombre pero suena a robot.

### Con un control

Conectalo por cable o Bluetooth y apretá un botón: el juego cambia solo, y las ayudas muestran los botones de tu control. Si tocás el teclado, el mouse o la pantalla, vuelve a lo de antes.

| | Xbox | PlayStation |
|---|---|---|
| Moverse | Palanca izquierda o cruceta | Palanca izquierda o cruceta |
| Mirar | Palanca derecha (apretarla centra la vista) | Palanca derecha (apretarla centra la vista) |
| Saltar, planear, elegir | A | ✕ |
| Olfatear | X o LB | □ o L1 |
| Correr y trepar | RT, LT o B. Apretar la palanca izquierda lo deja puesto | R2, L2 o ○. Apretar la palanca izquierda lo deja puesto |
| Pausa, saltar una escena | ☰ | Options |
| Volver, en los menús | B | ○ |
| Sonido | Botón de vista | Share |

Si un control genérico tiene los botones cambiados, **Ajustes → Botones del control → Configurarlos uno por uno** los pide de a uno y los recuerda para ese control. Ahí también está la sensibilidad para mirar y la vibración.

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
- `modelos/`: los animales (`bosque.js`) y las texturas (`texturas.js`). Son scripts con los datos adentro, para que el juego también abra con doble clic. No se editan a mano.
- `tools/modelos/`: con qué se hicieron. Cada animal es un script de Python para Blender 5.3; `texturas.py`, `hojas.py` y `cielo.py` arman las texturas, las ramitas y las nubes, y `empacar.py` junta todo en `modelos/`. `exportar_glb.py` saca copias `.glb` para abrir en otros programas.
- `tools/PLAN_GRAFICO.md`: qué se mejoró en lo visual, los clips de las patitas, cómo rehacer los modelos y qué medir para que siga fluido.
- `manifest.json`, `sw.js`, `iconos/`: la app instalable. Al publicar cambios, subí el número de `VERSION` en `sw.js`.
- `audio/`: la voz de la narradora, una pista por línea.
- `tools/voces.py`: graba las voces. Usa `guion.json` (los textos), `tonos.json` (cómo se actúa cada línea) y `abuela.pt` (la voz elegida). Hace varias tomas por línea y se queda con la mejor. Si cambiás un texto, cambialo también en `index.html`. Las líneas desde `hola` son de la Historia leída: `DICE` y `RATOS`, en `index.html`, dicen cuándo suena cada una. Una línea nueva también va en `VOCES`, en `sw.js`.

## Créditos

- [Three.js](https://threejs.org) r160, licencia MIT.
- Voz sintética: [Qwen3-TTS VoiceDesign](https://huggingface.co/Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign), Apache 2.0.
- Fotos de corteza, hojas, helechos, suelo y piedra: [Poly Haven](https://polyhaven.com), CC0.
- Letras: [Grandstander](https://fonts.google.com/specimen/Grandstander) y [Nunito](https://fonts.google.com/specimen/Nunito), SIL Open Font License 1.1.
- Modelos: hechos para este juego en [Blender](https://www.blender.org).
- Música y efectos: generados por el propio juego.

En el juego están en el menú, en "Créditos", y resumidos en la pantalla de carga.
