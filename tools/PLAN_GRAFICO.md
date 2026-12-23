# Plan gráfico y de animación

Qué se veía mal, qué se cambió, cómo se rehacen los modelos en Blender y qué mirar para que siga fluido.
Medido el 23/12/2026 en una placa integrada (Intel UHD), ventana de 1025×768.

## 1. Diagnóstico

| Se veía | Por qué | Qué se hizo |
|---|---|---|
| Rendijas blancas entre los troncos lejanos | El cielo no tomaba el color de la niebla cerca del horizonte | La cúpula se funde con la niebla abajo; hay una capa baja de bruma |
| Verde lima, poco otoño | El color final no tocaba los verdes | Giro suave de los verdes hacia oliva en el pase final |
| Pasto cercano quebrado y plástico | Pocas articulaciones por hoja y rayas muy marcadas | Hojas de 6 tramos cerca, puntas secas, bases hundidas en la tierra |
| Suelo borroso de cerca | Una sola escala de textura | Relieve por paralaje, grano fino cerca, 1500 hojas y 230 ramitas sueltas |
| Tocón como bloque verde, musgo estirado | Cilindro con la textura proyectada de arriba | Tocón modelado con anillos y corteza; el musgo se proyecta por los costados |
| Arbustos como espuma | Silueta demasiado pareja | Brotes que asoman, huecos y ramitos de bayas |
| Patitas como mangas | Sin muñeca ni dedos | Modelo nuevo con brazo, mano y dedos |

## 2. Qué se siguió al pie de la letra y qué se adaptó

- **`.glb` con Draco**: están en `tools/modelos/glb/`, pero el juego no los carga. Un `.glb` comprimido necesita servidor y un decodificador aparte, y el juego hoy abre con doble clic. Sigue usando `modelos/bosque.js`.
- **`EffectComposer`**: el juego ya tenía su propio posproceso en pocos pases (tono ACES, brillo solo en lo muy luminoso, rayos de sol, color, viñeta). Cambiarlo por `EffectComposer` sumaba pases sin mejorar la imagen. Se agregó FXAA donde no hay MSAA.
- **Sombras en cascada (CSM)**: no se usaron. La niebla tapa lo lejano y las sombras suaves actuales alcanzan; tres cascadas redibujarían el bosque tres veces.
- **Módulos separados**: el código está en secciones con título dentro de `index.html`. Los módulos ES tampoco abren con doble clic.
- **Patas y mezclador**: `AnimationMixer` mezcla poses (posición, muñeca, dedos) en vez de huesos sueltos. Así el hombro siempre queda bien puesto al mezclar dos clips.

## 3. Dónde está cada cosa en `index.html`

| Buscar | Qué es |
|---|---|
| `const LEVELS` | Los cuatro niveles: resolución, pasto, oclusión, rayos y MSAA. En Ajustes: Altos, Medios, Bajos o Automáticos |
| `const patch=` | Viento, musgo, nieve, luz a través de las hojas: se agrega a cualquier material |
| `const PATAS=` | Los clips y sus pesos |
| `const racha=` | Rachas de viento compartidas por hojas, mariposas y mosquitos |
| `const flutter=`, `const nube=` | Mariposas y mosquitos |
| `const anima=` | Pequeñas animaciones del HUD; no corren si el sistema pide menos movimiento |

### Clips de las patitas

| Clip | Dura | Cuándo |
|---|---|---|
| `reposo` | 6 s, en bucle | Quieta: respira, cambia el peso, le tiemblan los dedos |
| `andar`, `galope` | un paso | Atados a la distancia recorrida, así la pata no patina |
| `salto` | según la velocidad vertical | Se estira, se recoge, se abre para caer |
| `caer`, `dejar` | 0,34 y 0,30 s | Se suman encima de lo que esté haciendo |
| `colgada`, `trepar` | 4 s y un paso | En un tronco. Al bajar, `trepar` corre al revés |
| `sostener` | 3 s, en bucle | Con comida en las patas |
| `juntar`, `escarbar`, `golpe` | 0,58, 0,92 y 0,80 s | Gestos con entrada y salida suaves |

Para probar uno: abrir el juego y escribir en la consola `ardilla.PATAS.gesto('escarbar')`.

El balanceo de la cámara va aparte del paso y se regula en Ajustes, de 0 a 100 % (viene en 60 %).

## 4. Rehacer los modelos en Blender

Dentro de Blender 5.3, por MCP (`execute_blender_code`) o en su editor de texto, cambiando las dos rutas:

```python
import os
R = r"C:\ruta\al\repo\tools\modelos"
os.environ["CACHETES_PARTES"] = r"C:\ruta\a\partes"      # carpeta de trabajo; tiene que existir
os.environ["CACHETES_CLIPS"] = R
os.environ["CACHETES_GLB"] = R + r"\glb"
G = {}
for f in ("comun", "patita", "detalles", "exportar_glb"):
    exec(compile(open(rf"{R}\{f}.py", encoding="utf-8").read(), f, "exec"), G)
```

Eso deja las piezas en la carpeta de trabajo y los `.glb` en `tools/modelos/glb/`. Para que el juego las use hay que empacar. La carpeta de trabajo tiene que tener **todas** las piezas, también los animales y las texturas:

```powershell
& "C:\Program Files\Blender Foundation\Blender 5.3\5.3\python\bin\python.exe" tools\modelos\empacar.py C:\ruta\a\partes
```

- **Escala**: 1 unidad del juego = 1 m en el `.glb`, y representa unos 20 cm reales. Para tamaño real, escalar por 0,2.
- **Ejes**: arriba es +Y. El origen de la patita es el ojo de Canela.
- **Nombres**: `Tocon`, `Raiz`, `Bellota`, `Racimo`, `Repisa`, `Farol`, `Patita`. Huesos: `brazo > mano > dedos`.
- **Materiales**: `corteza`, `cascara`, `baya`, `hongo`, `hierro`, con el color pintado en los vértices.
- **Clips**: si cambian en el juego, se vuelven a pasar con `hornear_clips.js` y después se exporta.
- **Árboles**: se arman en el juego, con tronco, ramas y ramitas de hojas recortadas por separado (`treeGeo` y `ramas`). El recorte de las hojas sale de `hojas.py`.

## 5. Rendimiento

Tres vistas del bosque, promedio por cuadro. «Antes» es el commit `a7dec92`.

| Nivel | Antes | Ahora |
|---|---|---|
| Altos | 31,8 ms | 32,0 ms |
| Medios | 22,5 ms | 22,0 ms |
| Intermedio (solo automático) | 18,0 ms | 17,6 ms |
| Bajos | 13,7 ms | 13,2 ms |
| Dibujos por cuadro | 343 | 311 |
| Triángulos (Altos) | 3,07 millones | 3,15 millones |

Antes de dar por bueno un cambio gráfico:

- [ ] Medios por debajo de 25 ms y Bajos por debajo de 16 ms en una placa integrada.
- [ ] No más de 420 dibujos por cuadro en la vista más cargada. Se ve en la consola: `let i=ardilla.ren.info;i.autoReset=false;i.reset();ardilla.post.render();i.render.calls`
- [ ] Texturas por debajo de 60 MB. Hoy son unos 47 MB.
- [ ] Lo repetido va con `inst()`: un solo dibujo para muchas copias. Con `celda` no se dibuja lo que está fuera de cuadro.
- [ ] El desenfoque del HUD, solo en computadora y en Altos (`data-vidrio`).
- [ ] Nada nuevo usa `rnd()` antes de los árboles: corre el azar fijo y mueve ramas que usa la escena del encierro. Para eso está `hs2(n)`.
- [ ] Probar con doble clic, sin servidor.
