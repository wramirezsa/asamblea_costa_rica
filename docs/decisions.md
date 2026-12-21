# Decisiones técnicas

Formato: fecha · decisión · motivo · impacto.

---

## ADR-001 — API REST de SharePoint en vez de scraping HTML

**2026-09-02**

**Decisión.** Leer los datos por `/_api/web/lists/getbytitle(...)/items` en
lugar de parsear el HTML del sitio.

**Motivo.** La API está abierta sin autenticación y devuelve JSON tipado. El
HTML de SharePoint es generado y cambia con cualquier retoque de plantilla;
la API es estable y trae campos que el HTML ni muestra (cédula, profesión,
biografías, redes).

**Impacto.** ETL mucho más corto y robusto. Dependemos de que la Asamblea no
cierre el acceso anónimo: si eso pasa, `data/raw/` conserva la última copia
buena y habría que reevaluar. Riesgo registrado en el backlog.

---

## ADR-002 — Verificación TLS relajada contra asamblea.go.cr

**2026-09-02**

**Decisión.** En `etl/lib/sharepoint.py` se usa un contexto SSL sin
verificación de cadena.

**Motivo.** El servidor manda una cadena incompleta (no incluye el
certificado intermedio). Los navegadores lo resuelven descargando el
intermedio vía AIA; Python no lo hace y falla con
`unable to verify the first certificate`. No es un problema nuestro sino de
la configuración del servidor.

**Mitigación.** El host está fijo en el código, solo se hacen `GET`, no se
envían credenciales ni datos del usuario, y todo lo que se lee es información
pública. El riesgo real es que alguien en la red sirva datos falsos; se
acota con las verificaciones de integridad del ETL (conteo de 57, cuadre por
partido).

**Alternativa descartada por ahora.** Empaquetar el certificado intermedio y
verificar contra él. Es lo correcto a futuro; queda en el backlog.

---

## ADR-003 — El hemiciclo agrupa por bancada, no por curul real

**2026-09-02**

**Decisión.** Las 57 curules se dibujan en 5 arcos concéntricos y se asignan
por bancada en el orden PPSO, PLN, PFA, PUSC, CAC (izquierda a derecha del
Directorio). La interfaz lo declara con un aviso permanente.

**Motivo.** La Asamblea **no publica** el asiento de cada diputación. Existe
la norma (Reglamento del Ceremonial Protocolar, art. 15) y hay reportes de
prensa sobre el acomodo, pero no el detalle persona-curul. Inventar la
asignación individual sería exactamente el tipo de mentira que hunde el
proyecto.

**Impacto.** El mapa se lee correctamente como distribución política, que es
su función principal. Lo que no puede afirmarse es "esta persona se sienta
aquí". Si aparece la fuente real, solo cambia `publish_web.py`: el frontend ya
lee `hemiciclo.confianza`, que pasaría de `derivado` a `oficial`.

---

## ADR-004 — Colores de bancada derivados de las banderas oficiales

**2026-09-02**

**Decisión.** `etl/derive_colores.py` extrae el color cromático dominante de
la bandera oficial de cada fracción, acota luminosidad y saturación para que
se lea sobre fondo oscuro, y respeta el tono.

**Motivo.** Elegir colores "a ojo" es una decisión editorial invisible que el
lector no puede auditar. Derivarlos de un activo oficial los hace trazables:
cada color guarda `derivado_de` y `hex_derivado`.

**Detalle.** Cuando dos bancadas quedan a menos de 22° de tono (pasó con PFA
y CAC, ambas amarillas), se corre el tono de la bancada **más pequeña** lo
mínimo necesario y se marca `separado_por_colision: true`. CAC se movió 11°
(de `#fbbe0e` a `#fb930e`). El color original nunca se pierde.

**Impacto.** Las 5 bancadas con escaños quedan a ≥22° entre sí, legibles para
la mayoría de daltonismos por diferencia de tono y luminosidad a la vez.

---

## ADR-005 — El frontend no consulta fuentes externas

**2026-09-02**

**Decisión.** `web/` solo lee `web/public/datos/asamblea.json` y los activos
locales. Las fotos se descargan y se sirven desde el propio sitio.

**Motivo.** Tres razones: no le generamos carga a la Asamblea con cada visita;
el sitio no se cae ni se degrada si la fuente está caída; y la fecha del dato
mostrada al usuario es siempre cierta, porque corresponde a una extracción
concreta.

**Impacto.** Los datos se actualizan cuando corre el ETL, no en vivo. El
sitio muestra siempre la fecha de extracción para que quede explícito.
Automatizarlo está en el backlog.

---

## ADR-006 — Sin `backdrop-filter` sobre el mapa

**2026-09-02**

**Decisión.** El velo del panel de detalle usa fondo opaco en vez de
`backdrop-filter: blur()`. `.lienzo` lleva `isolation: isolate` y `.panel`
lleva `will-change: transform`.

**Motivo.** Al combinar `backdrop-filter` con la animación de zoom del SVG,
Chrome dejaba una capa GPU obsoleta: una mancha clara sobre el mapa que
sobrevivía a repintados forzados y no correspondía a ningún elemento del DOM.

**Impacto.** Efecto visual casi idéntico, sin el artefacto. Si en el futuro
se agregan más capas animadas sobre el mapa, revisar esto primero.

---

## ADR-007 — El plenario NO es un hemiciclo: se agrega la vista 3D del salón

**2026-09-02**

**Decisión.** Se reconstruye el salón de sesiones en 3D con su forma real —sala
rectangular, dos bancadas escalonadas enfrentadas, mesa del Directorio al
fondo— y se ofrece como vista alternativa. La vista de arcos se renombra a
**"Composición"**.

**Motivo.** Fotografías del plenario mostraron que la sala no tiene forma de
hemiciclo. El diagrama de arcos, presentado como si fuera el salón, afirmaba
algo falso sobre el espacio físico. Como *diagrama de composición* sigue siendo
válido y es una convención reconocida internacionalmente para mostrar reparto
de escaños; el problema era la etiqueta, no el gráfico.

**Datos del edificio** (prensa, verificados): inaugurado en octubre de 2020,
arquitecto Javier Salinas, 57 curules con previsión estructural para 114, cada
curul con pantalla táctil y sistema de votación electrónica. La prensa reporta
que "las curules tienen exacta distribución en el nuevo plenario que en el
actual".

**Alcance de lo reconstruido.** La forma general de la sala está respaldada por
fotografías: **dos gradas por bancada**, no tres. El conteo exacto por grada es
una lectura de esas fotos, no un plano oficial. Queda marcado como
`sala.confianza = "reconstruido"` y declarado en pantalla. Si aparece el plano,
solo cambia la constante `GRADAS` en `publish_web.py`.

**Impacto.** La vista 3D carga en un fragmento aparte (241 KB comprimidos) que
solo se descarga si la persona entra a ella; el arranque del sitio no cambia.

---

## ADR-008 — Los retratos del 3D van en Billboard

**2026-09-02**

**Decisión.** Los retratos sobre cada curul siempre miran a la cámara
(`<Billboard>` de drei) en vez de estar fijos hacia el pasillo.

**Motivo.** Con las caras orientadas al pasillo, al girar la sala media bancada
quedaba de espaldas: solo se veía el aro de color. El propósito de la vista es
reconocer personas; un retrato que se puede perder de vista no cumple.

**Impacto.** El retrato funciona como marcador legible desde cualquier ángulo.
El escritorio y la silla sí conservan su orientación real hacia el pasillo, que
es lo que da la lectura de "dos bancadas enfrentadas".

---

## ADR-009 — El Directorio se sienta en la mesa, no en las bancadas

**2026-09-02**

**Decisión.** Las tres personas que presiden la sesión (Presidencia, Primera y
Segunda Secretaría) se ubican en la mesa del Directorio, de cara al plenario.
Las bancadas pasan de 57 a **54 curules**.

**Motivo.** Es como funciona el salón: quien preside no ocupa su curul durante
la sesión. Mostrar 57 en las bancadas daba una imagen falsa de la sala.

**Fuente.** Página oficial de Integración del Directorio Legislativo. El
extractor (`etl/fetch_directorio.py`) no parsea el HTML por estructura: busca
los nombres del padrón dentro del texto y lee el cargo contiguo. Si un nombre
no está en el padrón, no se acepta; si falta alguno de los tres de la mesa,
falla en vez de dibujar la mesa vacía o inventada.

**Directorio 2026-2030** (los seis cargos, todos de PPSO): Yara Jiménez Fallas
(Presidencia), Gerald Bogantes Rivera (Primera Secretaría), Reynaldo Arias Mora
(Segunda Secretaría), Esmeralda Britton González (Vicepresidencia), Kattya Mora
Montoya (Primera Prosecretaría), Nayuribe Guadamuz Rosales (Segunda
Prosecretaría).

**Impacto.** `GRADAS` en `publish_web.py` suma 54. El cargo aparece en la ficha
y en el globo con una insignia dorada, y quienes presiden llevan un aro dorado
extra en el 3D.

---

## ADR-010 — El escudo va separado del muro de listones

**2026-09-02**

**Decisión.** El escudo nacional se dibuja a 0,55 unidades del muro del fondo,
mientras los listones quedan a 0,09–0,23. Antes estaba pegado a ellos.

**Motivo.** Compartían casi la misma profundidad y la GPU no podía decidir cuál
va delante (*z-fighting*): al mover la cámara, el escudo se veía rayado con las
líneas de los listones atravesándolo.

**Origen del escudo.** Es el logotipo que la propia Asamblea publica en
`SiteAssets/Asamblea Logo.png`, que es el escudo nacional. `fetch_assets.py`
genera además una versión en bronce, porque en el salón el escudo es un relieve
metálico y no la versión a color. El símbolo no se altera: solo su acabado.

---

## ADR-011 — La cámara no puede salirse del salón

**2026-09-02**

**Decisión.** En cada cambio de la cámara se mide, en la dirección que está
mirando, cuánto puede alejarse antes de tocar un muro, y ese valor se le pasa a
`maxDistance`. La sala se cerró por los cuatro costados y se le puso cielo raso.

**Motivo.** Al alejarse, la cámara atravesaba los muros y se veía el salón por
fuera, flotando en el vacío. Eso rompe la sensación de estar adentro.

**Lo que NO funciona, y por qué.** El primer intento recortaba directamente la
posición de la cámara en cada cuadro. Falla: OrbitControls recalcula esa
posición a partir de ella misma, así que el recorte se realimenta, la cámara
colapsa sobre el punto de mira y **la pantalla queda en negro**. El síntoma
engaña, porque no lanza ningún error en consola.

El cálculo va en el evento `onChange` del propio control, no en `useFrame`: así
no compite con OrbitControls ni depende de prioridades del bucle de render.

**El punto de mira sí se puede recortar**, y se recorta contra una **caja**
(`MIRA`). OrbitControls guarda el objetivo tal cual, no lo deriva de la cámara,
así que no hay realimentación. Al principio se usó `maxTargetRadius`, que es
una **esfera**: en una sala larga eso dejaba fuera de alcance las curules del
fondo y las de la entrada, justo las que había que revisar.

**Volar a una curul.** Al seleccionar a alguien —o al dejar una sola persona en
el buscador— la cámara viaja hasta su curul. Se animan **juntos** el objetivo y
la posición, y se llama `update()`: ese par coherente es lo que OrbitControls
espera. Mover solo la posición es lo que rompía la vista.

---

## ADR-012 — Bancada izquierda entera de PPSO, derecha toda la oposición

**2026-09-02**

**Decisión.** La bancada izquierda tiene **28 curules, todas de PPSO**, y la
derecha **26**, con PLN (17), PFA (7), PUSC (1) y CAC (1). Dos gradas por
bancada.

**Motivo.** El reparto deja de ser una elección nuestra y pasa a estar anclado
a una fuente. La prensa reportó que "PPSO quedó al lado izquierdo del
Directorio con 28 de sus diputaciones, mientras PLN, PFA y las fracciones de
una persona quedaron en el sector derecho" (observador.cr, abril 2026).

Ese 28 no cuadraba contra las 31 diputaciones de PPSO y quedó anotado como
inconsistencia de la prensa. **Cuadra al descontar las tres que se sientan en
la mesa del Directorio**: 31 − 3 = 28. Y las demás fracciones suman
exactamente 26. Total 54, que son las curules de bancada.

**Impacto.** Dentro de cada bancada las curules se llenan por tramos continuos
que abarcan ambas gradas, no grada por grada; de lo contrario un partido
quedaría todo adelante y otro todo atrás. La asignación individual sigue sin
ser un dato público y se mantiene declarada como ilustrativa (ADR-003).

---

## ADR-013 — Curaduría manual del mapa de curules

**2026-09-02**

**Decisión.** Se crea `data/curated/asignacion_curules.json`, editado a mano,
donde se registra qué diputación ocupa cada curul. El ETL **nunca** lo
sobreescribe. Lo curado manda; lo que falta se coloca por regla automática.

**Numeración.** `S{sección}-F{fila}-A{asiento}`:
- **Sección 1** oficialismo (izquierda del Directorio), **sección 2** oposición
- **Fila 1** pegada al pasillo central; **fila 2** contra la pared
- **Asiento 1** el más cercano al Directorio, contando hacia la entrada
- La mesa del Directorio usa `MESA-1..3` y viene de fuente oficial

**Motivo.** La Asamblea no publica el asiento de cada persona y no hay indicios
de que lo vaya a hacer. Levantarlo por observación directa es la única vía. Lo
importante es que **no se confunda con un dato oficial**: cada curul lleva
`origen` (`curado` | `derivado`) y el sitio lo muestra —al pasar el puntero se
ve la curul y si ya fue verificada, y el aviso lleva el conteo de avance.

**Validaciones.** El repartidor reporta, sin corregir: curul inexistente, slug
fuera del padrón, curul asignada dos veces, persona en dos curules, alguien de
la mesa del Directorio puesto en bancada, descuadre entre personas y asientos
libres, y una curul curada cuyo partido contradice su sección.

**Herramienta.** `python etl/curules.py` imprime el mapa y lo que falta por
curar. Es el tablero de avance de esta tarea.

---

## ADR-014 — Solo se publica lo que la Asamblea mantiene al día

**2026-09-02**

**Decisión.** Se auditó la vigencia de todas las listas grandes midiendo el año
de última modificación. El sitio solo muestra los conjuntos vivos: leyes
aprobadas, mociones e intervenciones. Cada bloque exhibe **la fecha en que la
Asamblea tocó el dato**, no la de nuestra extracción.

**Motivo.** Publicar un conjunto congelado en 2016 como si fuera vigente sería
engañoso aunque el dato en sí sea cierto. Y mostrar la fecha del ETL en vez de
la de la fuente escondería exactamente lo que hay que hacer visible: cuándo
un conjunto deja de alimentarse.

**Hallazgo.** La mayor parte del catálogo está abandonado: órdenes del día
2016, uso de la palabra 2018, asistencia y actas 2019, uso de vehículos 2021,
proyectos dictaminados 2022. Eso descarta publicar gasto por diputación como
dato vigente, que estaba en el backlog.

**Impacto.** El sitio muestra tres bloques con su sello de frescura. Si mañana
uno se congela, se nota solo, sin que nadie tenga que auditarlo.

---

## ADR-015 — Verificar que una fuente no sirve ≠ verificar que no existe ninguna

**2026-09-02**

**Contexto.** Al fundamentar la solicitud de transparencia se buscó qué norma
obliga a la Asamblea a publicar datos. Se encontró la **Ley 10520**, se
verificó que su artículo 2 excluye al Poder Legislativo, y se concluyó que
**no existía ley aplicable**, dejando la gestión apoyada solo en la
Constitución y en la Ley 9097.

**El error.** Esa conclusión era falsa. Existe la **Ley N.º 10554, Ley Marco
de Acceso a la Información Pública** (vigente desde el 1.º de noviembre de
2024), cuyo artículo 5, inciso b), incluye expresamente a los **Poderes
Legislativo y Judicial** entre los sujetos obligados. Lo encontró el dueño del
proyecto con una búsqueda directa.

**Por qué importa.** La carta habría llegado con un fundamento débil,
invocando una norma constitucional genérica cuando existía una ley específica
con plazos, formatos abiertos exigidos y régimen sancionatorio. Una gestión
real se habría debilitado.

**Regla que queda.** Comprobar que una fuente concreta no sirve es un
hallazgo. Afirmar que **no existe ninguna** es una afirmación mucho más fuerte
que exige agotar la búsqueda: probar varias formulaciones, buscar por el
nombre genérico de la categoría, revisar si hay normas posteriores y leer el
texto oficial, no resúmenes. Si aun así no aparece, se dice **"no lo
encontré"**, nunca **"no existe"**.

Es el mismo principio que la regla número uno del proyecto, aplicado a la
investigación: un vacío declarado con honestidad vale más que una conclusión
cómoda.

---

## ADR-016 — La solicitud se funda en la Ley 10554

**2026-09-02**

**Decisión.** La solicitud de transparencia se apoya en la **Ley N.º 10554**
como norma principal, con la Constitución (arts. 27 y 30) como respaldo y la
Ley 9097 como vía subsidiaria.

**Motivo.** La 10554 obliga expresamente al Poder Legislativo (art. 5.b) y
aporta lo que las otras no: plazo de **diez días hábiles** (art. 10), entrega
**en formatos abiertos** (art. 13), **acuse de recibido** obligatorio (art.
12), publicación oficiosa actualizada (art. 16), amparo por omisión (art. 14)
y **régimen sancionatorio** (art. 15). Su Transitorio único dio seis meses
desde octubre de 2024 para actualizar los sitios web: ese plazo venció.

La Ley 9097 queda subsidiaria porque su propio artículo 3 excluye los asuntos
con procedimiento y plazos específicos, y la 10554 ya los establece.

**Detalle práctico.** La 10554 (art. 11) exige **únicamente** nombre,
identificación, información solicitada y medio de respuesta —sin firma y sin
justificar motivos—, mientras la 9097 (art. 4) sí exige firma. La carta
incluye firma porque cubre ambas vías sin costo. Lo que no se hace es explicar
por qué se pide la información: la ley prohíbe condicionarlo a eso.

**Estado.** Enviada el 2026-09-02. A la espera de respuesta.

---

## ADR-017 — Ruteo propio y "¿Quién te representa?"

**2026-09-03**

**Contexto.** Se investigó qué existe ya en Costa Rica. **Acontecer** tiene un
Monitor Legislativo con votaciones en tiempo real, más de 5.000 expedientes
rastreados cada 30 minutos, transmisión en vivo y canal de Telegram.
**Delfino** publica voto nominal. Ambos con redacción detrás.

**Conclusión estratégica.** No competir en monitoreo: ahí perdemos. Pero
**ninguno tiene representación visual del plenario** —usan tablas, fotos
miniatura y contadores—, y el mapa de curules no lo publica nadie, ni la
Asamblea. Ese es el terreno propio: la dimensión espacial y humana. Ellos
responden "qué pasó hoy"; nosotros, "quiénes son y dónde están".

**Decisión 1 — Ruteo.** Se agregan tres rutas con History API, sin
dependencias: `/`, `/diputado/{slug}` y `/provincia/{provincia}`. Título y
descripción cambian según la ruta.

**Motivo.** El sitio vivía en una sola dirección: no se podía enlazar a una
diputación. Nadie comparte lo que no puede enlazar, y los buscadores no tenían
qué indexar más allá de la portada. Es el cuello de botella de la difusión.

**Decisión 2 — "¿Quién te representa?"** Banda superior con las siete
provincias y su número de diputaciones. Al elegir una, el plenario resalta a
esas personas.

**Motivo.** Casi nadie llega buscando "datos legislativos", pero mucha gente no
sabe quiénes son sus diputaciones, y en Costa Rica se eligen **por provincia**.
Esa pregunta sí existe, la respuesta ya estaba completa en el padrón, y vivía
escondida en un selector entre otros controles.

**Bug que destapó el ruteo.** Todas las rutas de datos e imágenes eran
**relativas** (`datos/asamblea.json`, `assets/fotos/...`). Desde
`/diputado/villalta` resolvían a `/diputado/datos/...` y daban 404: **el sitio
entero se rompía en cualquier enlace directo**, sin error visible más allá de
la pantalla de carga. Se centralizaron en el ayudante `recurso()` de
`rutas.ts`, que respeta `BASE_URL` por si algún día se publica bajo un
subdirectorio.

**Regla que queda:** al servir un sitio de una sola página con rutas anidadas,
toda referencia a un recurso debe ser absoluta. Una ruta relativa funciona en
la portada y falla en todo lo demás.

**Orden en móvil.** El mapa quedaba enterrado bajo cinco filas de controles.
Con `order` en CSS, en pantalla chica va: cabecera → provincias → composición →
**mapa** → filtros. Lo que nos distingue se ve sin hacer scroll.

---

## ADR-018 — El voto nominal SÍ es extraíble desde la transmisión

**2026-09-03**

**Hallazgo.** Se probó de punta a punta con la sesión **Ordinaria #58 del 27 de
agosto de 2026** (`dzBsCitMFAo`, 4 h 20 m) y funciona.

**1. Las sesiones del Plenario tienen subtítulos automáticos en español.**
Cuatro de cuatro los tienen (`es`, `es-orig`). Las Comisiones Plenas, no.
No hace falta transcribir con Whisper: YouTube ya lo hace.

**2. El ritual de votación es rigurosamente regular**, y por eso parseable:

> «Abrir puertas. **Revisión 497**. Cerrar puertas **con 43 diputados**.
> Iniciar votación. […] Finalizar votación. **42 en contra, uno a favor.
> Rechazado**.»

De una sola sesión se extrajeron automáticamente **149 votaciones** con sus
totales y resultado, **132 conteos de diputaciones presentes** (rango 39 a 46)
y **161 identificadores de moción**. La suma favor+contra coincide con los
presentes declarados.

**3. El tablero en pantalla trae el voto nominal completo.** Extrayendo el
fotograma en el instante que marca el subtítulo, se obtiene:

```
Lista de Señoras y Señores Diputados
A favor — Voto: 1        Joselyn Sáenz Núñez
Contra  — Voto: 42       [42 nombres en cuatro columnas]
No-Votación — Total: 2   José María Villalta, Sigrid Segura
```

Texto tabular, alto contraste, perfectamente legible. **Y cuadra con el
subtítulo**: la revisión 497 decía «42 en contra, uno a favor» y el tablero
muestra exactamente eso. Dos fuentes independientes que se confirman.

**4. No hace falta descargar la sesión entera.** El formato 137 (1080p mp4 por
https) permite que ffmpeg salte al segundo exacto y saque un fotograma suelto.
Tres fotogramas costaron ~450 KB cada uno.

**Lo que esto significa.** Costa Rica tendría por primera vez el **voto
nominal en formato abierto y estructurado**, además de un proxy de asistencia
por votación. Ni la Asamblea lo publica ni existe en ningún otro lado en
formato reutilizable.

**Regla de validación, no negociable.** Solo se publica una votación cuando el
tablero y el subtítulo **coinciden en los totales**, y cuando todos los nombres
del tablero se resuelven contra el padrón de 57. Si no coinciden, se reporta y
no se publica. Es la regla número uno aplicada a una fuente nueva.

**Cabos sueltos, honestos:**
- Los nombres se truncan con «…» en el tablero. Se resuelven por prefijo
  contra el padrón, que ya tenemos completo; hay que verificar que ningún
  prefijo sea ambiguo entre las 57.
- Descargar video de YouTube va contra sus términos. La extracción por salto
  es mucho más liviana que bajar la sesión, pero el punto sigue abierto. La
  vía limpia es la lista **«Solicitud de Audios»** de `/ca/`: pedir el
  material por el canal formal, que además refuerza la gestión de
  transparencia ya enviada.
- El ASR confunde algunos números («revisión 52» donde debía decir 502). Por
  eso el número de moción debe cruzarse contra `mociones_total`, que ya
  tenemos con sus 26.923 registros y su calificación.

---

## ADR-019 — Índice de sesiones y extracción de totales: qué se derivó y qué no

**2026-09-04**

Construidos los pasos 1 y 2 de la tubería de ADR-018: `etl/fetch_sesiones.py`
(índice) y `etl/fetch_votaciones.py` (totales desde el subtítulo). Corridos
sobre todo el período: **77 sesiones, 3.215 votaciones**. Cinco decisiones
merecen quedar escritas, porque en todas se eligió declarar antes que rellenar.

**1. Una sesión puede ocupar varios videos, y agruparlos es derivado.**
La extraordinaria #21 se suspendió el 1 de setiembre y siguió el 2; la
ordinaria #31 igual, del 29 al 30 de junio. Contar cada video como una sesión
inflaba el total de 77 a 80. Pero la Asamblea **no declara en ninguna parte**
que dos videos sean la misma sesión: se infiere de que ella misma les puso el
mismo tipo y número. Queda marcado con `_agrupado_por`.

**2. La numeración se cuenta desde 1, no desde el primer video que aparece.**
El índice arranca en la ordinaria #3. Reportar huecos solo entre el mínimo y el
máximo habría escondido que faltan la #1 y la #2. Hallazgo real: **seis
sesiones del Plenario del período no tienen transmisión archivada** —
ordinarias 1, 2, 6 y 20; extraordinarias 8 y 20.

**3. Ningún dato se toma prestado del ciclo anterior.** Si un ciclo de votación
no repite «revisión N», la búsqueda hacia atrás encontraba la del ciclo previo
y le atribuía el voto a la moción equivocada. Se acotó la ventana con una
frontera en el fin de la votación anterior. Preferimos `None` declarado a un
identificador prestado. Solo **948 de 3.215** votaciones tienen número de
revisión legible, y así se dice.

**4. Rechazar con mayoría simple no es una contradicción.** Aparecieron dos
votaciones «rechazadas» con más votos a favor que en contra (30-23 y 34-20).
No es error de lectura: es el umbral de **dos tercios (38 de 57)** operando.
Se anota en el campo `_umbral` y solo se advierte cuando el rechazo ocurre
habiendo superado incluso ese umbral, que sí sería anómalo.

**5. Cero votaciones puede ser el dato correcto.** Diez sesiones no tienen
ninguna: la ordinaria #60 fue control político —«quedan en el uso de la
palabra… levantamos la sesión»— y no se votó nada. Para no confundir eso con
un parser roto, el script advierte solo cuando hay **cero votaciones pero sí
marcadores del ritual** en el subtítulo. Ese aviso apareció en tres sesiones y
destapó un fallo real: el patrón no contemplaba «40 **votos** en contra, nueve
a favor», con la palabra «votos» del lado contrario. Corregirlo recuperó
**479 votaciones** que se estaban perdiendo en silencio.

**El dato NO es publicable todavía**, y el JSON lo dice en `_publicable: false`.
Falta el paso 3 (leer el tablero) y el paso 4 (contrastar). Lo que hay hoy son
totales cantados por la Presidencia y transcritos por una máquina que se
equivoca: en la ordinaria #15 aparecen **59 votos emitidos**, más que las 57
diputaciones. Está reportado, no corregido. Publicar eso sin contrastar es
exactamente lo que la regla número uno prohíbe.

**Prueba de regresión.** La revisión 497 de la sesión #58 sale del extractor
como «1 a favor, 42 en contra» con el tablero en `1:19:45`. Coincide con el
fotograma verificado a mano en ADR-018, al segundo. Ese caso queda como prueba
fija: si algún día deja de dar eso, algo se rompió.

**Cabo suelto de ADR-018 que queda cerrado: los nombres truncados no son un
problema.** Se midió contra el padrón: bastan **9 caracteres** para distinguir
a las 57 diputaciones. La única colisión a 8 son *Antonio Barzuna Thompson* y
*Antonio Trejos Mazariegos*, y se resuelve en el carácter siguiente. El tablero
trunca alrededor de los 20 («Antonio Barzuna Thom…»), muy por encima del
umbral. El riesgo residual no es el truncamiento sino que el tablero use una
**variante del nombre** distinta a la del padrón, y eso solo se comprueba
contra fotogramas reales. Nota aparte: seis primeros apellidos se repiten —hay
cuatro Mora—, así que un tablero que mostrara solo apellidos sí sería ambiguo.
Muestra el nombre completo.

*Actualización 2026-10-08 — el riesgo residual se confirmó.* Releyendo el
fotograma de la revisión 497: el tablero escribe «**Roberth** Junior
Barrant…» y el padrón oficial «**Robert** Junior Barrantes Camacho». A 9
caracteres el prefijo no calza. El cruce del paso 3 necesita una tabla de
equivalencias curada a mano, no coincidencia por parecido. Las tildes («Ruiz»
en el tablero, «Ruíz» en el padrón) sí se resuelven normalizando.

---

## ADR-020 — El portal vigente está en `/pa/datosabiertos/`: la auditoría de abandono miraba ubicaciones viejas

**2026-10-08**

**Qué pasó.** La solicitud de transparencia del 2 de setiembre le dijo a la
Asamblea que asistencia, uso de vehículos y combustible, salarios, viajes y
ejecución presupuestaria «dejaron de alimentarse hace años». La respuesta
oficial del 1 de octubre remitió a `/pa/datosabiertos/`. Verificado contra la
API ese mismo día: el portal se actualiza mes a mes, con archivos publicados
en setiembre y octubre de 2026. **En lo esencial, la Asamblea tenía razón.**
Lo que estaba congelado eran las ubicaciones viejas —`opendata`,
`Diputados/Asistencia_Diputados`, `Diputados/UsoVehiculosYCombustiblesXDiputado`—,
no la publicación.

**Por qué se nos pasó.** `/_api/web/webs` responde 401, así que los subsitios
no se pueden enumerar; la auditoría recorrió los que conocíamos.
`pa/datosabiertos` es un subsitio anidado que no estaba en esa lista. Es la
segunda vez del mismo error de ADR-015: verificar que una fuente concreta no
sirve no es verificar que no existe ninguna.

**Regla nueva.** Antes de declarar muerto un conjunto, buscar su
**sucesor**: la navegación del propio portal, los enlaces de las páginas
institucionales y, si hace falta, preguntar. Un conjunto que se detiene de
golpe en una fecha suele indicar mudanza, no abandono.

**Consecuencias.**

- Corregidos en `fuentes-de-datos.md`: la asistencia en «Lo que NO existe» y
  la auditoría de vigencia, que ahora incluye la tabla del portal vigente.
- **Se reabre el gasto por diputación** —salarios, vehículos, combustible,
  viajes—, que el backlog había descartado.
- La asistencia oficial existe **mensual, por diputación y por órgano**, no
  por sesión. Sirve, siempre que se muestre con su fecha y su granularidad.
  La leyenda de sus columnas es oficial; «Prog» significa «Programadas No
  Realizadas».
- La afirmación de que las actas traen el voto nominal queda **sin
  verificar**: el enlace oficial del SIL a las actas del Plenario respondió
  404 a nuestro cliente. Si se confirma, el acta sería la fuente oficial del
  voto nominal, por encima de la transmisión (ADR-018).
- En la próxima comunicación con la Asamblea corresponde **reconocer** que
  esos conjuntos no estaban abandonados, sino reubicados.

---

## ADR-021 — El voto nominal y la asistencia por sesión salen del acta oficial del SIL, no de la transmisión

**2026-10-08**

**Hallazgo.** Siguiendo las rutas que la Asamblea marcó en rojo en una
captura de su respuesta, se revisó el SIL+ (`produccion.asamblea.go.cr/SILConsulta`,
que se consulta con un usuario anónimo propio: `USR_SIL_ANONIMO`). El acta
oficial de la sesión ordinaria #58 (27/08/2026) es un `.docx` de texto que
trae:

- **«Diputados presentes»**: 50 nombres. Es la asistencia por sesión.
- **171 votaciones con lista nominal completa.** En cada una: «Nombre
  Propuesta» (p. ej. `REVISION MOCION FONDO #497 EXP 24290`, con número de
  expediente), «A Favor (Voto: n)», «En Contra (Voto: n)» y «No-Votación
  (Total: n)», con los nombres completos, sin truncar.
- **Cero descuadres**: en las 171, el total declarado coincide con los
  nombres listados.
- La revisión 497 coincide **nombre por nombre** con el fotograma del
  tablero verificado a mano (ADR-018).
- El extractor por subtítulo había encontrado 149 votaciones en esa sesión;
  el acta tiene 171. **Al subtítulo se le escapaba el 13 %.**

La sesión aparece en la lista del SIL+ el mismo día, pero **el texto del
acta llega después**: el 9 de octubre, las dos sesiones del 8 todavía
respondían «[30016] No existe un texto asociado». *(Corrección: en un primer
momento se dijo que el acta se publicaba el mismo día; lo que aparece ese día
es la fila de la sesión, no el texto.)*

El módulo **«Asistencia a Sesiones Legislativas»** (pantalla
`CNSASISTENCIASESION`) devuelve JSON por sesión y por diputación:
`Cedula_Diputado`, órgano, tipo y número de sesión, fecha, hora y
`Nombre_Asistencia` (PRESENTE, AUSENTE…). Liga por **cédula**, que ya está en
el padrón: no hay que pelear con variantes de nombre. Falta confirmar si
cubre el Plenario; en la muestra revisada solo aparecían comisiones.

**Decisión.** El acta del SIL pasa a ser la **fuente primaria** del voto
nominal y de la asistencia por sesión al Plenario. Es oficial, completa y de
texto: no necesita OCR ni reconocimiento de voz, y no depende de los términos
de uso de YouTube. La tubería de la transmisión (ADR-018 y ADR-019) queda
como **contraste independiente**, no como fuente: sus totales sirven para
detectar actas incompletas. El paso 3 de esa tubería —leer el tablero en el
video— ya no hace falta.

**Protocolo** (capturado en el navegador, sin autenticación):

1. **Sesión.** `GET /SILConsulta/Monitor/Principal` → `POST /SILConsulta/Monitor/Iniciar`
   → `POST /SILConsulta/SIL_CNSACTAPLENARIO_PRINCIPAL`, que abre la pantalla
   y deja las cookies.
2. **Búsqueda por fechas.** `POST .../SIL_CNSACTAPLENARIO_PRINCIPAL/Procesar`
   con `FormData`; cada campo va como `base64|<valor en base64>`:
   `accion=Buscar`, `marco=ff_CNSACTAPLENARIO_FiltroFechas`, `adjuntos=[]`,
   `datos={"Fecha_Inicio":"dd/mm/aaaa 00:00:00","Fecha_Fin":"…","marco":"ff_CNSACTAPLENARIO_FiltroFechas","accion":"Buscar"}`.
   Después, `POST .../Datos` con `marco=ll_CNSACTAPLENARIO_Actas` devuelve las
   filas: `IdSESION`, `Id_Sesion`, `Id_Orden_Dia`, `Numero_Sesion_1`,
   `Fecha_Sesion`, `Nombre_Tipo`.
3. **Acta.** `POST .../Procesar` con `accion=TextoActaSQL`,
   `marco=ll_CNSACTAPLENARIO_Actas` y
   `datos={"seleccion":[<fila>],"marco":"ll_CNSACTAPLENARIO_Actas","accion":"TextoActaSQL"}`
   responde `{"accion":"archivoAbrir","id":"<hex>"}`. Luego
   `GET /SILConsulta/Utilidades/DescargarArchivo?id=<hex>` entrega
   `TextoActa_<Id_Orden_Dia>.docx`. Variantes de acción:
   `TextoSQLActaResumen` y `TextoSQLActaFirmada`.

**Reglas.**

- Es una aplicación interna sin API documentada y puede cambiar sin aviso. El
  ETL falla ruidosamente si cambia la forma de una respuesta; nunca adivina.
- Ritmo prudente: una sesión a la vez y con pausa. Es un servidor de
  producción de la Asamblea.
- **Nombres.** El acta usa variantes respecto del padrón. En la #58, las
  votaciones dicen «Roberth Junior Barrantes Camacho», y la lista de
  presentes usa formas cortas («Gréthel Ávila Vargas», «Roberth J. Barrantes
  Camacho», «Edgardo Vinicio Araya Sibaja»). Hace falta una tabla de
  equivalencias curada a mano, como la de curules; nunca coincidencia
  aproximada.
- **Validaciones antes de publicar.** En cada sección, total declarado =
  nombres listados. Todo votante figura en presentes. Ningún nombre queda
  fuera de las 57. La suma de votos no supera a los presentes.

**Incidente.** Al capturar el protocolo, un clic en «Texto acta» descargó el
acta de la #58 a la carpeta Descargas del usuario antes de que la
intercepción estuviera bien puesta: se había interceptado la función
equivocada. Se le informó en el momento. Las capturas siguientes se hicieron
interceptando `gaMonitor.archivoAbrir`, sin descargar nada.

**Implementación (2026-10-08).** `etl/lib/sil.py` (cliente), `etl/lib/acta.py`
(lector y validaciones) y `etl/fetch_actas.py` (orquestador). Lo que la
primera captura no mostraba y hubo que descubrir al implementarlo:

- **Todos** los campos de formulario viajan como `base64|…`, no solo los de
  `Procesar`. Y el servidor exige los encabezados `sistema`, `basedatos` y
  `diseno`. Sin eso responde «Error del Sistema #70727574» con código 200.
- Antes de abrir la pantalla hay dos pasos (`ObtenerBundleSistema` y
  `ObtenerContextosVisuales`), y la pantalla se abre con
  `parametros={"sistema":"SIL","basedatos":"SIL","ventanaPrincipal":true}`.
  El rango de fechas se fija con `Contexto`.
- ~~Este servidor sí manda la cadena TLS completa.~~ **Falso, corregido en
  ADR-024:** manda solo su certificado, igual que el SharePoint. En Windows
  funcionaba porque el sistema baja el intermedio solo; en Linux fallaba. Se
  sigue verificando TLS, con el intermedio guardado en `etl/lib/certs/`.

El formato del acta **cambia a lo largo del período**, y el lector lo
contempla sin adivinar:

- En mayo, la lista de presentes viene **numerada y en dos columnas**
  («1.Nogui Acosta Jaén» / «1. Álvaro Ramírez Bogantes»).
- La fecha del día 1 lleva ordinal («Viernes 1º de mayo de 2026»). La línea
  del rango de la legislatura («Del 1º de mayo de 2026 al 30 de abril de
  2027») no es la fecha de la sesión.
- El nombre de la propuesta puede ocupar dos líneas («MOCION SESION» /
  «EXTRAORDINARIA 27 AGOSTO»).
- Hay títulos en mayúsculas sostenidas («MOCIÓN DE PLAZO CUATRIENAL») que no
  son nombres.

En cada caso, mientras no se ajustó el lector, la votación afectada quedó
marcada como **no publicable**: el diseño falla del lado seguro.

**Resultado de la primera corrida completa (2026-10-09).** 109 sesiones del
Plenario (1 de mayo al 7 de octubre de 2026) y **4.780 votaciones nominales,
todas publicables**: en cada una cuadran los totales con los nombres y todos
los nombres se resuelven contra el padrón. Las listas de presentes tienen
entre 47 y 57 nombres. Hay 19 sesiones sin votaciones nominales.

Reglas que salieron de revisar los datos y que se aplican desde ahora:

- **El resultado (aprobada o rechazada) solo se publica si lo que anunció la
  Presidencia coincide con la lista.** En 98 votaciones no coincide: la frase
  correspondía a otra votación cercana, o la Presidencia se corrigió al
  hablar («Cuarenta y cuatro…, ocho en contra» con 48 en la lista). Esas
  quedan con resultado `None`. No se deduce de los conteos, porque el umbral
  depende de la materia.
- **Que alguien vote sin figurar en la lista de presentes es un hecho del
  acta, no un error de lectura.** Pasa en 5 sesiones, con una persona en
  cada una. Se conservan los dos hechos (`votaron_sin_figurar_en_presentes`)
  y no se corrige ninguno.
- **Las actas tienen erratas en los nombres**, incluida una pérdida de la
  primera letra («attya», «osé»). La tabla curada tiene 16 equivalencias,
  todas con su motivo. Una variante nueva corta la lista y se reporta con la
  línea donde se cortó; no se adivina.

---

## ADR-022 — Cómo se muestran las votaciones y la asistencia en el sitio

**2026-10-09**

- **Dos archivos.** El resumen de asistencia viaja en `datos/asamblea.json`
  (+4 KB). Las 4.780 votaciones van en `datos/votaciones.json`: ~800 KB, que
  comprimidos son ~56 KB. Se pide solo al abrir una ficha, al llegar a la
  sección «Votaciones del Plenario» o al entrar por un enlace a una votación,
  y una sola vez.
- **Solo pasa lo validado.** `publish_web.py` copia únicamente las votaciones
  con `publicable = true`.
- **El color nunca va solo.** En el mapa, cada voto lleva color **y** símbolo
  (✓ a favor, ✕ en contra, – no votó). En el globo y en las listas, además,
  va la etiqueta. Quien no figura en la lista de esa votación queda
  atenuado, igual que con los filtros.
- **Resultado solo verificado.** «Aprobada» o «Rechazada» aparece solo si lo
  que anunció la Presidencia coincide con la lista. Si no, dice «Resultado
  sin verificar», con la explicación en el globo de ayuda (ADR-021).
- **Asistencia = lista de presentes del acta.** La ficha muestra «figura en
  la lista de presentes de X de las Y actas publicadas», con el período. El
  porcentaje se declara como cálculo propio. Si la persona votó en sesiones
  donde no figura en la lista, se dice tal cual, sin corregir a ninguna de
  las dos fuentes.
- **Enlaces compartibles.** `/votacion/{tipo}-{número}-{orden}` (p. ej.
  `/votacion/ordinaria-58-4`) abre el mapa con esa votación, y cambian el
  título y la descripción para compartir.
- **Fuente a la vista.** Cada vista de votación dice de qué acta sale y
  enlaza al SIL, donde cualquiera la puede consultar.
- **Pendiente:** el salón 3D todavía no colorea por voto; la votación se ve
  en la vista de composición.

---

## ADR-023 — Gasto por diputación: remuneración y combustible, tal como se publican

**2026-10-09**

`etl/fetch_gasto.py` lee del portal vigente de datos abiertos (ADR-020) los
Excel mensuales de **remuneración** (`SalarioDiputados`) y **combustible**
(`ConsumoCombustible`) desde mayo de 2026. Los meses anteriores son de la
Asamblea anterior y no se mezclan.

- **Se muestra lo publicado, sin cuentas propias.** Dieta, gastos de
  representación y remuneración bruta por mes, y el monto de combustible por
  mes. Nada se suma ni se promedia en el sitio. La nota oficial («no se
  incluyen los subsidios por incapacidad») va junto a los montos, porque
  explica por qué un mes puede salir más bajo.
- **Vacío no es cero.** Una celda de combustible vacía es «Sin dato
  oficial». El asterisco del archivo es «Renunció a la ayuda técnica», como
  dice su propia nota.
- **Cuadres:** dieta + representación = bruta en cada fila, y la suma de
  combustible = la fila TOTAL de cada mes. Todos cuadran.
- **Columnas por encabezado**, no por posición: cambian entre años («Salario
  Bruto» / «Remuneración Bruta»).
- **Nombres «Apellidos Nombre».** Se comparan rotando las palabras, que es
  comparación exacta del mismo nombre, y también rotando las variantes ya
  curadas. Lo demás va a la tabla curada (5 entradas nuevas, cada una con
  su motivo).
- **Caso Joselyn Sáenz — resuelto por decisión humana (2026-10-09).** Los
  archivos de gasto dicen «Sáenz **Blanco** Joselyn»; el padrón y las actas,
  «Joselyn Sáenz **Núñez**». El segundo apellido no coincide y eso no cumple
  el criterio de la tabla, así que el ETL no lo resolvió solo. La persona
  responsable del proyecto decidió que es la misma diputación (única Joselyn
  Sáenz, Frente Amplio). Quedó en la tabla curada con `decidido_por` y la
  inconsistencia escrita. Las fuentes no se corrigen.
- **Fuera por ahora:** uso de vehículos (un registro por viaje, con la
  diputación dentro de un texto) y viajes al exterior (montos con formatos
  mezclados, «¢382,795.94» y «¢ 811.037,00»). Leerlos mal sería inventar
  cifras: requieren su propio tratamiento.

## ADR-024 — Actualización y publicación automáticas en GitHub (Actions + Pages)

**2026-10-09**

La tarea programada de Windows (documentada en `docs/test-playbook.md`)
necesita la computadora encendida. El responsable del proyecto pidió que el
sitio se mantenga al día **sin su intervención**. El repositorio es público
(`wramirezsa/asamblea_costa_rica`), así que GitHub Actions y GitHub Pages son
gratuitos y no hace falta ninguna cuenta ni servicio nuevo.

- **`.github/workflows/actualizar.yml`.** Todos los días a las 06:17 de Costa
  Rica (cron `17 12 * * *` en UTC; GitHub puede atrasarlo en horas de mucha
  carga) corre `etl/actualizar.py --fuentes sil` en Ubuntu con Python 3.12,
  guarda en el repositorio lo que cambió en `data/` con la identidad
  `github-actions[bot]`, compila el sitio y lo publica en GitHub Pages
  (`https://wramirezsa.github.io/asamblea_costa_rica/`). El historial de git
  queda como bitácora pública de qué dijo la fuente y cuándo. También se
  puede correr a mano desde la pestaña Actions.
- **Hallazgo: el SharePoint solo responde desde Costa Rica.** La primera
  corrida completa en la nube falló en `fetch_diputados.py`: tres intentos de
  120 s agotados (366 s). Comprobado desde afuera con check-host.net:
  `www.asamblea.go.cr` no conecta desde ningún nodo extranjero (10 nodos, 9
  países, puertos 443 y 80, con y sin `www`); el SIL+ sí (8 de 10). Detalle
  en `docs/fuentes-de-datos.md`, «Trampas conocidas». Consecuencia: **la
  nube corre solo `--fuentes sil`** (actas: presentes y voto nominal, lo que
  más cambia). El padrón, el Directorio, la actividad y el gasto necesitan
  una computadora en el país que corra `--fuentes sharepoint` y suba
  `data/`; el push dispara la publicación. Un servidor en Costa Rica lo
  resolvería del todo, pero es de pago y el proyecto no tiene esa
  dependencia.
- **La cabecera ya no aparenta frescura.** Mostraba `generado`, que es
  cuándo se armó el payload; con la nube compilando a diario habría dicho
  «hoy» aunque el padrón tuviera semanas. Ahora `publish_web.py` publica
  `extraido` por fuente: la cabecera muestra la extracción más vieja y el
  pie y el tooltip, la de cada fuente.
- **Aviso de datos viejos.** `revisar()` avisa si una fuente lleva más de 7
  días sin actualizarse (`VIGENCIA_DIAS`), con el comando que la refresca.
  En la nube eso abre el issue: es como se entera alguien de que la
  computadora local dejó de correr.
- **Un push a `main` que toque `web/` o `data/` solo publica.** No le pide
  nada a la Asamblea.
- **Las mismas reglas del ETL.** Código 1: no se guarda ni se publica nada,
  el sitio sigue con el último dato bueno y la corrida queda en rojo (GitHub
  avisa por correo). Código 2: se guarda y se publica, porque lo no
  publicable ya quedó fuera, y se abre o actualiza un issue «La actualizacion
  automatica requiere atencion» que la primera corrida sin avisos cierra.
- **«Todo corre local» se reinterpreta así:** sin dependencias de pago, y el
  ETL sigue siendo Python plano que corre igual en cualquier máquina. Si
  GitHub dejara de servir, el sitio se compila y se sube a cualquier
  hosting estático.
- **En la nube no se vuelven a bajar las actas.** Los `.docx` no se versionan
  (pesan de 72 KB a 160 MB; mediana 2,6 MB) y en la nube no persisten entre
  corridas. Volver a bajar cada día las de la ventana de 14 días sería cargar
  el servidor de la Asamblea para nada. `actualizar.py` pasa `--solo-nuevas`
  a `fetch_actas.py`: un acta ya procesada sin su `.docx` en disco se
  conserva tal como quedó; solo se bajan las nuevas. Si cambia el lector o la
  tabla de equivalencias, las actas viejas se reprocesan en local, donde
  están los archivos, como antes.
- **Hallazgo TLS: el SIL+ tampoco manda el intermedio** (corrige ADR-021).
  Los dos servidores usan el mismo certificado `*.asamblea.go.cr`, firmado
  por *GlobalSign GCC R3 DV TLS CA 2020*, y mandan solo la hoja. Windows
  completaba la cadena solo, por AIA; Linux no, y la verificación fallaba
  (probado: solo raíces → `CERTIFICATE_VERIFY_FAILED`; raíces + intermedio →
  correcto). El intermedio público quedó en
  `etl/lib/certs/globalsign_gcc_r3_dv_tls_ca_2020.pem`, bajado de la URL
  AIA del propio certificado y verificado contra *GlobalSign Root CA - R3*.
  Vence el 2029-03-18. El SIL+ sigue verificando TLS; si la Asamblea cambia
  de certificadora, falla ruidosamente. Con el mismo archivo se podría volver
  a verificar también el SharePoint (ADR-002): queda en el backlog.
- **Aviso de actas sin texto, corregido.** `revisar()` miraba
  `sin_documento`, que solo cubre la ventana de la corrida: un acta que nunca
  trajera texto habría salido de la ventana sin que nadie se enterara. Ahora
  compara el índice del SIL+ contra lo procesado.
- **La tarea de Windows cambia de papel** (decidido por el responsable del
  proyecto el mismo día: «que suba sola»). Corre
  `actualizar.py --fuentes sharepoint --completo --subir` en una **copia del repo
  dedicada** (`%USERPROFILE%\AsambleaAbierta\repo`), nunca en la copia de
  trabajo: así no toca lo que alguien esté editando. Antes de extraer se pone
  al día con GitHub; al terminar bien hace commit de `data/raw`,
  `data/processed` y `data/assets` (nunca `data/curated/`, que edita una
  persona), se rebasa sobre los commits del bot y hace push, que publica el
  sitio. No sube nada si la copia no está en `main` o si tiene commits sin
  subir que no sean suyos (prefijo `Datos (SharePoint):`); lo avisa con
  código 2. `--completo` suma fotos, banderas y colores: `fetch_assets.py`
  salta lo que ya existe, así que cuesta casi nada y una diputación nueva
  trae su foto sola. Corre a las 06:00 o, si la computadora estaba apagada, apenas
  se enciende y hay red. Si corriera todo, sus cambios en las actas
  chocarían con los commits del bot.
- **La copia no va en `AppData`.** La primera se creó en `%LOCALAPPDATA%`
  desde la app de Claude, que corre empaquetada (MSIX): Windows virtualiza
  esas escrituras en una carpeta privada del paquete y el Programador de
  tareas no las ve (primero `0x8007010B`, «nombre de directorio no válido»;
  sin carpeta de inicio, `can't open file`). En `%USERPROFILE%` no hay
  virtualización. **Verificado el 2026-10-09:** la tarea, lanzada por el
  Programador, extrajo el SharePoint en unos 80 s, sin avisos, hizo commit y
  push, y la publicación que disparó dejó el sitio con el padrón, la
  actividad y el gasto de esa corrida y las actas de la nube.
- GitHub desactiva los flujos programados de los repositorios públicos tras
  60 días sin actividad. Si el sitio deja de actualizarse, revisar primero
  la pestaña Actions.
- **Cloudflare tampoco sirve para el SharePoint (probado el 2026-10-21).**
  Un Worker temporal, llamado desde Costa Rica, corrió en Vancouver (YVR) y
  Miami (MIA): el plan gratuito no garantiza el centro de datos de San José.
  El SharePoint respondió `522` (la conexión no se estableció en ~20 s) y el
  SIL+, de control, `200` en ~1 s. Es el mismo bloqueo que ve GitHub. El
  Worker se borró. La computadora en Costa Rica sigue siendo la única vía
  gratuita; si no corre, el sitio sigue en pie con esa parte fechada.
  En la semana del 14 al 21 de octubre subió datos 5 de 8 días. El historial
  del Programador de tareas muestra por qué: a las 06:00 la computadora
  estaba **suspendida** y la tarea no la despierta (`WakeToRun` apagado); se
  pone al día al encenderla, si ese día se enciende. El 2026-10-20 sí
  arrancó (12:41) pero terminó a los 36 s con `0xC000013A` (proceso cerrado
  a la fuerza, como Ctrl+C): la tarea abre una ventana de consola y esa
  ventana se cerró antes de terminar. No dejó bitácora ni subió nada; el
  sitio siguió con el dato del día anterior, fechado.

## ADR-025 — Secciones con ruta propia y una página de Fuentes

**2026-10-09**

El sitio era una sola columna: votaciones, actividad y fuentes solo se
encontraban bajando, y nada arriba decía que existían
(`docs/arquitectura-informacion.md`). El responsable del proyecto aprobó el
plan completo.

- **Navegación fija** en la cabecera: Plenario · Votaciones · Actividad ·
  Fuentes. Cada sección tiene ruta propia (`/votaciones`, `/actividad`,
  `/fuentes`) y se enlaza; el Plenario sigue siendo la portada. Se eligieron
  rutas y no anclas de una página larga: cada sección queda enfocada, se
  puede compartir y atrás/adelante funciona como se espera.
- **Fuentes no afirma nada por su cuenta.** Las URL y las notas de cada
  conjunto vienen del payload, escritas por el ETL junto con los datos
  (`fuente_fracciones` y `votaciones_no_publicables` se agregaron para eso).
  Así la página no puede desalinearse de lo que de verdad se extrajo.
- **Dos textos que ya no eran ciertos.** El pie decía que el sitio no muestra
  asistencia ni votaciones nominales, y Actividad decía que la asistencia y
  los vehículos «dejaron de alimentarse». Lo primero se muestra desde
  ADR-021; lo segundo se mudó al portal de datos abiertos (ADR-020). Es la
  misma trampa de ADR-015: un texto escrito con lo que se sabía un día queda
  mintiendo cuando el proyecto avanza. Al cambiar lo que el sitio muestra, hay
  que releer el pie y Fuentes.
- **En celular** se mantuvo el mapa antes que los filtros, y solo la fila de
  navegación queda fija (la cabecera completa ocupaba un quinto de la
  pantalla).

## ADR-026 — Para que la gente llegue: salón 3D de portada, enlaces que se ven al compartir y la semana en el Plenario

**2026-10-12**

El contenido ya estaba; faltaba que circulara. La gente no visita bases de
datos: comparte, sobre todo por WhatsApp.

- **El salón 3D es la portada** del Plenario (vista inicial y primero en la
  página; abajo, controles y «¿Quién te representa?»). Pesa 244 KB
  comprimidos frente a 93 KB del resto, aceptable. El 3D no se modificó.
- **Páginas estáticas para compartir** (`etl/paginas_estaticas.py`, después
  de `npm run build`). WhatsApp, Facebook y X no ejecutan JavaScript: todos
  los enlaces mostraban la misma vista previa. Ahora hay un HTML por
  diputación, votación, provincia y sección, con su título, descripción e
  imagen, más `sitemap.xml` y `robots.txt`. Las imágenes salen del mismo
  payload que el sitio.
  - La tarjeta de una diputación muestra asistencia y **participación**
    («votó en X de Y»), no el reparto a favor/en contra: «4 478 en contra»
    es un conteo exacto pero engaña sin saber que la mayoría son mociones de
    trámite.
  - Imagen propia solo para votaciones de los últimos 120 días
    (`DIAS_IMAGEN_VOTACION`); las viejas usan la de portada. Sin ese tope,
    en el período serían unas 40 000 imágenes.
- **La última semana en el Plenario**, arriba de la lista de Votaciones:
  sesiones, votaciones y resultados; quién no figura entre los presentes
  (conteo directo de la lista del acta, que no dice si hubo permiso); quién
  votó distinto a la mayoría de su bancada (cálculo propio, declarado en
  pantalla: solo fracciones con 3 o más votos emitidos, los empates no
  cuentan). Un botón arma el texto para compartir por WhatsApp. La semana
  se cuenta desde la última sesión con acta, no desde hoy.
- **La ficha abre en «En el Plenario»**: asistencia y votos primero.

## ADR-027 — Revisión de diseño: que se entienda en dos segundos

**2026-10-12**

Revisión con la skill de crítica de diseño. Al entrar no había titular ni
instrucción, la barra de composición solo tenía números y colores, y
«¿Quién te representa?» había quedado al fondo de la página. Cambios (el
salón 3D no se tocó):

- **Titular con provincias arriba:** «¿Quién te representa y cómo vota?»,
  una línea que dice qué hacer y las provincias. Debajo, la barra y el
  salón. En celular las provincias van en una fila deslizable para que el
  salón entre en la primera pantalla.
- **Leyenda de bancadas pegada a la barra**, con el nombre de cada partido
  (la sigla en celular). Es también el filtro: el color deja de ser el único
  portador de significado, en la barra y en el salón. Se quitaron los chips
  duplicados de los controles y el selector de provincia, que repetía las
  provincias de arriba.
- **Contraste:** `--texto-3` pasa de `#6b7e9e` (3,86:1 sobre las tarjetas,
  no llegaba a AA) a `#8396b5` (5,29:1).
- **El salón ya no arranca como caja vacía:** un aviso detrás del lienzo que
  el primer cuadro de WebGL tapa. Es CSS sobre `.lienzo-3d`; `Plenario3D.tsx`
  no cambió.
- Texto corregido: «resaltadas aquí abajo» ya no era cierto con el mapa
  arriba.

## ADR-028 — Glosario de votaciones con cita literal del Reglamento

**2026-10-12**

Los títulos de las votaciones vienen del acta tal cual («REVISION MOCION
FONDO #2531 EXP 24290»): jerga que la gente no entiende. Mociones de fondo
y sus revisiones son 4 271 de 4 790 votaciones.

- **Fuente:** Reglamento de la Asamblea Legislativa, texto vigente
  (versión 52 de 52) en SINALEVI, de la Procuraduría (el SCIJ ahora
  redirige ahí). `data/curated/glosario.json`, curado a mano: 11 términos,
  cada uno con su artículo (39 bis, 119, 134, 137, 138, 148, 148 bis, 153,
  155, 156, 177), una explicación propia en lenguaje llano y una **cita
  literal**. Las 11 citas se verificaron carácter por carácter contra el
  texto vigente, dentro del artículo atribuido.
- **No se definió** «dispensa de lectura» (el Reglamento no usa esas
  palabras) ni «moción de consulta» (cabe en más de un artículo). Adivinar
  sería inventar; la página lo dice.
- **Solo GET:** SINALEVI carga el texto con un POST, así que no se automatizó
  la descarga. Si el Reglamento se reforma, hay que releer y volver a
  verificar las citas a mano.
- **En el sitio:** etiquetas en cada fila de la lista (con la explicación al
  pasar el mouse), explicación completa en la barra de la votación que se ve
  en el mapa y el glosario entero, plegado, en Votaciones. Fuentes lo
  declara como resumen propio.
- **Votaciones abre en «Última semana»** (todas las sesiones de los últimos
  siete días con acta) en vez de la última sesión, que a veces tenía una
  sola votación. Se agregó «Todas las sesiones» para buscar por propuesta o
  expediente; se pintan hasta 200 filas a la vez.
- Los datos de Votaciones se piden al abrir la sección. El detector de
  visibilidad de cuando todo era una sola página a veces no se disparaba y
  la lista se quedaba en «Cargando».

## ADR-029 — Los proyectos con más votaciones

**2026-10-12**

Un solo expediente, el 24.290 («Establecimiento de jornadas laborales
excepcionales para casos determinados que sean excepcionales y muy
calificados»), suma 4 237 de las 4 790 votaciones nominales del período,
casi todas mociones de fondo y sus revisiones. Eso es información y no se
veía.

- **El nombre sale del acta.** `lib/acta.expedientes_nombrados()` lee los
  encabezados «EXPEDIENTE N.º 24.290, NOMBRE…» de cada acta y corta en
  «ANTES CONOCIDO COMO» o «ANTERIORMENTE DENOMINADO». `fetch_actas.py` lo
  guarda por sesión (`expedientes`). Se reprocesaron las 111 actas desde los
  `.docx` locales: solo se agregó ese campo, nada más cambió.
- **Qué nombre se muestra:** el del acta más reciente **en que se votó**. Un
  acta puede traer un número equivocado (el 23.216, en
  `docs/fuentes-de-datos.md`, «Trampas conocidas»); tomar el nombre de
  cualquier acta lo arrastraría. Cuando un proyecto cambia de nombre, queda
  el de la sesión de la votación más reciente.
- **El número**, del campo de la votación o, si falta, del título
  («… EXP 24290»). Así la tarjeta y la búsqueda dan el mismo conteo.
- **En el sitio:** «Los proyectos con más votaciones» (los 5 primeros) en
  Votaciones, con votaciones, sesiones, fechas y un botón que filtra la
  lista. Explica por qué un proyecto disputado acumula miles: cada moción y
  su revisión se votan aparte.
- **Lección:** al escribir código con `` dentro de un heredoc del shell,
  la barra se perdió y quedó un carácter de control invisible (0x08) en la
  expresión regular, que nunca coincidía. Se revisó todo el código: no hay
  otros. Para código con barras invertidas, usar Write o Edit.

## ADR-030 — Asistente de preguntas («Preguntá»): la IA elige, el código calcula

**2026-10-13**

El responsable del proyecto pidió un espacio donde la gente pregunte y reciba
estadísticas del sitio, **gratis**. Riesgo principal: que una IA invente
cifras, que es justo lo que este sitio no puede hacer.

- **La IA no calcula ni recuerda datos.** Entiende la pregunta, elige una de 8
  herramientas (`asistente/src/herramientas.ts`) y redacta con lo que
  devuelven. Las herramientas son código determinista sobre los mismos datos
  publicados. Cada respuesta dice qué consultó y enlaza a la ficha, votación
  o sección donde verificarlo. Si no consultó nada, el sitio lo advierte.
- **Reglas en el prompt:** ninguna cifra fuera de una herramienta; sin
  opiniones ni calificaciones de personas, partidos o proyectos; «no figura
  en la lista de presentes» y no «faltó»; mencionar siempre las notas
  oficiales que explican un dato; solo temas del Plenario.
- **Notas oficiales por persona.** Las oraciones de las notas de los Excel de
  gasto que nombran a una diputación viajan con sus datos. Así, el ranking
  de asistencia explica la licencia de maternidad de Kristel Ward Hudson en
  vez de dejar un 34 de 112 sin contexto.
- **Datos precalculados** por el ETL (`etl/asistente_datos.py`):
  `datos/asistente.json` (70 KB) y `datos/asistente-votaciones.json` (421 KB,
  se pide solo para buscar votaciones). El Worker gratuito tiene 10 ms de
  CPU por pedido: no le alcanza para recorrer todo en cada pregunta. La
  búsqueda por tema usa el nombre del expediente que trae el acta («presupuesto»
  encuentra 23 votaciones aunque sus títulos sean códigos).
- **Dónde corre:** Worker de Cloudflare `asamblea-abierta-asistente`
  (`https://asamblea-abierta-asistente.wramirezsa.workers.dev`), cuenta del
  responsable del proyecto, plan gratuito. IA: Groq (`openai/gpt-oss-120b`,
  plan gratis, el mismo modelo que usa RC Tech, ver su
  `docs/agente-ia-plan.md`) y, de respaldo, Workers AI (mismo modelo, 10 000
  neuronas diarias gratis). **Nada puede cobrar:** el plan gratis de Workers
  no admite cobro por exceso y la cuenta de Groq no tiene tarjeta. Al pasar
  el límite, el asistente dice que volvió al tope del día.
- **Abuso:** 6 preguntas por minuto por IP (limitador de Workers, gratis),
  preguntas de hasta 400 caracteres, hasta 4 pasos de herramientas.
- **Privacidad:** la pregunta se envía a Groq o a Cloudflare para
  interpretarla; el sitio pide no escribir datos personales. El Worker no
  guarda las preguntas.
- **ADR-005 (cero llamadas externas desde el navegador)** se mantiene para las
  fuentes: el navegador solo llama al Worker propio, nunca a la Asamblea.
- **La clave de Groq** la pega el responsable en Cloudflare
  (`wrangler secret put GROQ_API_KEY`); nunca pasa por el repositorio ni por
  el chat. Sin clave, el asistente funciona solo con Workers AI.
- **Despliegue del Worker:** a mano, `cd asistente && npx wrangler deploy`
  (no está en el flujo de GitHub, que no tiene credenciales de Cloudflare).
  Los datos sí se actualizan solos: el Worker los lee del sitio publicado y
  los guarda 10 minutos.

### ADR-030, actualización 2026-10-14 — memoria, verificador de cifras y evaluación

- **Memoria de conversación:** la guarda el navegador (últimos 4 turnos) y se
  borra con «Nueva conversación» o al recargar. El Worker no guarda nada. El
  historial sirve solo para entender repreguntas; las cifras salen siempre de
  las herramientas.
- **Verificador de cifras (código, no instrucción):** toda cifra de la
  respuesta debe aparecer en lo que devolvieron las herramientas, la pregunta
  o la fecha. Si no, se pide una corrección; si insiste, no se publica y se
  responde «No pude verificar esa respuesta». Nació de un caso real: el modelo
  chico de Groq respondió «Hay 6 diputados en total».
- **Lo que no se deja a la obediencia del modelo:** las notas oficiales de la
  Asamblea sobre una persona (la licencia de maternidad de Kristel Ward
  Hudson) y el artículo del Reglamento en el glosario se agregan en código si
  el modelo los omite.
- **Cadena de modelos:** solo `gpt-oss-120b` (Groq y, de respaldo, Workers AI).
  Se probó sumar `gpt-oss-20b` de Groq por su cupo propio: inventó cifras y
  respondió fuera de tema (6 de 33 mal). Menos respuestas antes que falsas.
  Un modelo que dijo «sin cupo» no se reintenta hasta la espera que pidió.
- **Cupo gratuito real:** cada pregunta gasta unos 3 500 tokens tras la dieta
  (instrucciones y herramientas pasaron de ~1 800 a ~1 200 tokens por paso).
  Groq gratis tiene un tope diario de tokens que no informa en sus cabeceras
  (8 000 por minuto y 1 000 pedidos por día sí): en la práctica da unas
  decenas de preguntas al día, y Workers AI otras tantas. Las preguntas
  idénticas sin conversación previa se responden de caché 10 minutos.
- **Evaluación** (`asistente/prueba/evaluar.py`): 30 preguntas y 4
  conversaciones contra el Worker publicado, con la verdad calculada de los
  datos. Mejor corrida: **33 de 39, ninguna cifra equivocada**. Los fallos
  restantes fueron cifras bloqueadas por un error del propio verificador (ya
  corregido: leía «2026-09» como 202609), una respuesta sin la última fecha
  con acta (la herramienta ahora trae la frase exacta) y tropiezos del
  respaldo. **Cuidado:** una corrida completa gasta cerca de un tercio del
  cupo diario; tres corridas el 2026-10-14 lo agotaron. Correrla con
  `--rapido` salvo antes de un cambio importante.

### ADR-030, actualización 2026-10-14 (b) — respuestas directas, sin IA

`asistente/src/directas.ts`: las preguntas comunes e inequívocas se responden
con plantillas sobre los mismos datos, antes de llamar a cualquier modelo. Son
las 6 sugeridas de la página y patrones claros: curules de un partido o de
todos, mayorías, total de diputaciones, quién preside, el Directorio (en orden
de cargos), «¿qué es / qué significa…?» de un término del glosario, el
proyecto con más votaciones, quién no figura entre los presentes en la semana,
quién recibió más o menos combustible o remuneración, y «¿cómo vota…?» o la
asistencia de una persona cuando el nombre identifica a una sola (si hay
varias, como «Mora», decide la IA).

- No gastan cupo, no pueden inventar y responden al instante, incluso con el
  cupo de IA agotado. La página lo dice: «Respuesta directa de los datos, sin
  IA».
- Solo sin conversación previa: una repregunta necesita contexto y va a la IA.
- Ante la duda, `null`: la pregunta sigue a la IA como siempre.
- Probadas con datos reales (`prueba/directas.test.ts`, se corre empaquetando
  con esbuild). **Al probar desde la terminal de Windows con `curl`, las
  tildes llegan deformadas** y los patrones con «cuántas» o «quiénes» no
  calzan: probar desde Python (`evaluar.py`) o el navegador.

### ADR-030, actualización 2026-10-14 (c) — segundo modelo gratis: Qwen

El límite que se toca primero no es el diario sino el **por minuto**: Groq da
8 000 tokens por minuto *por modelo*, y una pregunta con corrección del
verificador gasta hasta 6 000. Con un solo modelo cabía más o menos una
pregunta por minuto.

- **Cadena:** `openai/gpt-oss-120b` → `qwen/qwen3.8-27b` (Groq, misma clave,
  cupo propio de 8 000 tokens/minuto y 200 000/día, gratis) → Workers AI.
  Qwen se evaluó solo antes de entrar: listas por fracción y provincia,
  votos de Villalta (3 423 + 320 + 259 + 793 = 4 795, cuadra), no califica
  diputaciones («¿quién es el peor?») y entiende repreguntas. Ninguna cifra
  falsa. Se le pide `reasoning_format: hidden` para que su razonamiento no
  se cuele en la respuesta.
- **Descartados:** Cerebras dejó de tener plan gratuito permanente (pide
  tarjeta; los créditos vencen). Gemini es gratis pero en ese plan Google usa
  los datos para entrenar: decisión del dueño del proyecto, no se activó.
  Más claves de Groq no suman: el cupo es por organización.
- **Ahorro de cupo:** el verificador ya no toma como cifras los números de
  una lista numerada («1.», «2)»): cada falso positivo costaba una llamada
  extra. Y `listar_diputaciones` entrega hechos los subtotales por fracción
  y provincia, porque el modelo los contaba de cabeza y el verificador
  (con razón) los bloqueaba. Probados contra los cuadres oficiales
  (`prueba/subtotales.test.ts`: 57, 31/17/7/1/1, 18/12/6/6/5/5/5).
- **Respaldo de Workers AI a media conversación:** fallaba porque Qwen omite
  `content` al llamar herramientas (gpt-oss manda `null`) y Workers AI exige
  el campo. Se normaliza. No se pudo probar en vivo el mismo día: el cupo de
  Workers AI estaba agotado.
- Para probar un modelo sin tocar código:
  `npx wrangler deploy --var MODELOS_GROQ:<modelo>` (y luego un `deploy`
  normal para volver a la cadena del código).

### ADR-030, actualización 2026-10-14 (d) — el aviso de límite dice la verdad

Un caso real: «¿De dónde es José Miguel Villalobos?» recibió «llegó a su
límite gratuito de hoy», y un minuto después la misma pregunta se respondió
bien. `gpt-oss-120b` había agotado su cupo del día, Qwen el de ese minuto y
Workers AI el del día.

- Si el primer modelo de Groq en liberarse vuelve en 20 s o menos, el Worker
  espera y reintenta (esperar no gasta CPU del plan gratis).
- El aviso dice cuánto esperar: «Hay muchas preguntas en este momento… Probá
  de nuevo en un minuto» si algún modelo vuelve en 15 minutos o menos; «de
  hoy» solo si no.
- Si un modelo falló por cupo y el siguiente por otra causa, se informa el
  cupo, no un error genérico.
- Saludos y agradecimientos («hola», «gracias») se responden sin IA, también
  a media conversación (`respuestaSaludo`, `prueba/saludos.test.ts`).

## ADR-031 — Identificador fijo por cédula y corridas cortadas que no frenan las siguientes

**Fecha:** 2026-11-09

**Qué pasó.** Del 31 de octubre al 9 de noviembre el padrón, la actividad y
el gasto no se actualizaron, aunque la tarea programada corrió cada día. El
31, la corrida se cortó en medio de `fetch_actividad` (`0xC000013A`: ventana
cerrada o suspensión) y dejó salidas del ETL a medias en la copia. Desde
entonces `preparar_subida` encontraba la copia con cambios, el `pull
--rebase` fallaba y la tarea terminaba con código 2 sin extraer nada. El
sitio siguió en pie con esos datos fechados, y las actas siguieron llegando
desde la nube.

Al destrabarlo apareció un segundo hallazgo: **el padrón oficial cambió un
nombre**. «Eder Hernández Ulloa» pasó a «Éder Francisco Hernández Ulloa»; el
registro de SharePoint es nuevo (Id 32 → 66), pero la cédula es la misma
(2-0670-0138): es la misma persona. Como el slug se deriva del nombre,
cambiaba de `eder-hernandez-ulloa` a `eder-francisco-hernandez-ulloa`, y eso
rompía la curul, la equivalencia de nombres y las URL compartidas de su
ficha. `fetch_gasto` lo detectó y se detuvo, como debe: no adivinó.

**Decisiones.**
- `data/curated/slugs_fijos.json`: slugs fijados a mano **por cédula**, con
  su motivo. `fetch_diputados.py` los aplica y lo declara en el registro
  (`slug_fijado_por`, `slug_derivado_del_nombre`). El nombre que se muestra
  es siempre el oficial vigente; solo el identificador se conserva. Se
  cruza por cédula, nunca por parecido del nombre. El ETL nunca lo
  sobreescribe.
- `actualizar.py --subir`: si la copia tiene cambios y **todos** son salidas
  del ETL (`data/raw`, `data/processed`, `data/assets`), se descartan y se
  avisa en la bitácora; la corrida los regenera. Cualquier otro cambio
  sigue deteniendo todo.
- Pendiente, a decisión del dueño de la computadora: correr la tarea con
  `pythonw.exe` (sin ventana que se pueda cerrar) y con `WakeToRun`.

### ADR-031, actualización 2026-11-12 — las actas que no cuadran se vuelven a revisar

Desde el 5 de noviembre aparecieron votaciones cuyo acta declara «No-Votación
(Total: N)» sin listar ningún nombre. Se verificó en el XML del .docx (sesión
91): donde van los nombres hay párrafos vacíos, sin tablas, cuadros de texto
ni texto oculto. El acta oficial viene así; el lector no se salta nada. Esas
votaciones se retienen (regla número uno).

Pero con `--solo-nuevas` (la nube) una sesión ya procesada no se volvía a
bajar nunca: si la Asamblea corregía el acta, el sitio no se enteraba. Ahora
una sesión con alguna votación no publicable no cuenta como procesada y se
vuelve a bajar en cada corrida, mientras siga en la ventana de días que
revisa `actualizar.py`. Al probarlo, el acta de la sesión 92 ya venía
corregida: 2 de sus 3 votaciones retenidas pasaron a cuadrar.

### ADR-031, actualización 2026-11-24 — la tarea arrancaba antes que el Wi-Fi

Del 12 al 24 de noviembre la tarea subió datos 4 días de 12. Las corridas
fallidas dejaron bitácoras vacías: el proceso moría en los primeros segundos.
El registro de Windows del 2026-11-24 lo explica: la computadora salió de
suspensión a las 8:00:03, la tarea arrancó en el acto, el proceso murió a
las 8:00:19 (`0x8007042B`) y el Wi-Fi recién se conectó entre 8:00:20 y
8:00:51.

- `actualizar.py --subir` espera hasta 3 minutos a tener conexión con
  GitHub antes de empezar; si no la hay, termina sin tocar nada.
- La tarea corre tres veces al día (06:00, 12:00 y 18:00) con `WakeToRun`:
  si la primera falla, la siguiente la recupera. Con `--fuentes sharepoint`,
  si los datos de hoy ya se subieron, termina sin repetir la extracción.
- Corre con `pythonw.exe`: sin ventana que se pueda cerrar sin querer.
  Ningún `git` ni paso abre ventana (`CREATE_NO_WINDOW`), y la salida queda
  en `data/bitacora/` como siempre. Con `pythonw` `sys.stdout` es `None`:
  el código ya no asume consola.
- **Publicación:** `actions/deploy-pages` falló 4 de 30 veces en noviembre con
  «No artifacts named github-pages were found», aunque el paquete se había
  subido; el propio mensaje pide reintentar. Si falla, el flujo espera 90 s
  y reintenta una vez.
- **Verificado el 2026-11-24:** lanzada desde el Programador de tareas, la
  corrida con `pythonw.exe` extrajo y subió sin abrir ventanas; una segunda
  corrida el mismo día terminó en segundos («ya se subieron»). Respaldo de
  la tarea anterior: `%USERPROFILE%\AsambleaAbierta\tarea-respaldo-2026-11-24.xml`.

## ADR-032 — Uso de vehículos y viajes al exterior, fila por fila

**2026-11-24**

`etl/fetch_vehiculos_viajes.py` lee del portal de datos abiertos (ADR-020)
los Excel mensuales de **uso de vehículos** (`UsoVehiculos`, boletas de
transporte) y de **viajes al exterior** (`GastosViajes`, viajes
institucionales) desde mayo de 2026. ADR-023 los había dejado fuera por sus
formatos; este es su tratamiento propio.

- **Fila por fila, sin sumar**, como el resto del gasto. Cada boleta y cada
  viaje se muestran tal como se publican. El monto de una boleta es la
  columna TOTAL (litros × precio del combustible del viaje).
- **Vehículos: la diputación viene dentro de DEPARTAMENTO**, escrita a mano
  de 63 formas («DIP. X», «DIPUTADA X PPS», «DIP.CINDY BLANCO GONZALEZ»). Se
  quita el prefijo y la sigla de partido y se resuelve exacto o por la tabla
  curada. Se agregaron 24 variantes que cumplen el criterio de la tabla o un
  precedente ya aceptado (segundo nombre omitido, inicial, errata de una
  letra, nombre de pila y primer apellido únicos entre las 57), cada una con
  su motivo. **Siete quedaron sin asignar** a la espera de decisión humana:
  «Mangell León Villalobos» (el padrón dice Mc Lean), «Sadie Britton
  González» (el padrón dice Esmeralda), «Nayuribe Rosales», «Daniel Siesar»,
  «Fernando Obadia», «Edgardo Vinicio», «Kristel Lizethward Hudson».
- **Lo que no se atribuye a una persona:** «varias diputaciones»,
  «diputados y asesores» y las oficinas («Segunda Secretaría DL»), aunque se
  sepa quién ocupa el cargo. El sitio dice cuántas boletas quedaron sin
  asignar, y que una diputación sin boletas no es lo mismo que no haber
  usado vehículos.
- **Cuadres:** la fila TOTAL del archivo contra la suma de filas (cuadra);
  litros × precio contra TOTAL (en mayo y junio 12 boletas de diputaciones
  no cuadran: se publican con su TOTAL y marcadas). Cuatro boletas del
  informe de julio traen fecha de 2024: se publican con esa fecha, marcadas.
- **Viajes: montos en formatos mezclados** («¢382,795.94», «¢ 811.037,00»,
  0, «No aplica»). Solo se leen los dos formatos de miles conocidos, por
  expresión exacta; lo demás se muestra como texto. Fechas como texto
  («19 de octubre del 2026») o como número de serie de Excel (46282) se
  convierten y se dice que venían así.
- **Un viaje en dos informes** (el 465, setiembre y octubre) se publica una
  vez con los meses en que aparece; si cambiara entre archivos, se avisa.
  La **nota oficial** de setiembre (los viáticos de la presidenta eran un
  adelanto sujeto a liquidación) se muestra junto al viaje: se vincula solo
  porque nombra a la persona. Octubre repitió los mismos montos sin nota:
  no se afirma que se liquidó.
- **No hay informe de viajes de mayo de 2026** en el portal (85 archivos
  revisados). El sitio dice que no se publicó, no que no hubo viajes.
- Los viajes de funcionarios y los nombres de choferes no se publican: no
  son gasto de una diputación.

### ADR-032, actualización 2026-11-24 — las 7 variantes dudosas, decididas

La persona responsable del proyecto aceptó 6 (Daniel Siesar, Nayuribe
Rosales, Fernando Obadia, Mangell León Villalobos, Edgardo Vinicio, Kristel
Lizethward Hudson): en todas el nombre de pila es único entre las 57 y el
destino de la boleta está en la provincia de esa diputación. Quedaron en la
tabla curada con `decidido_por`. **Rechazó «Sadie Britton González»**: los
apellidos son los de Esmeralda Britton González, pero el nombre de pila es
otro y ninguna fuente oficial los vincula. Quedó en la lista `rechazadas` de
la tabla: el ETL ya no la reporta como pendiente, y se reconsidera solo con
un dato oficial nuevo.

## ADR-033 — El SIL+ también se cerró al exterior: todo se extrae desde Costa Rica

**2026-12-21**

**Qué pasó.** Desde el 11 de diciembre la corrida diaria de la nube falló
todos los días (11 seguidas): el paso de actas reintentaba unos 6 minutos y
terminaba con `FuenteError`. Las actas del sitio quedaron congeladas en la
extracción del 10 de diciembre (sesiones hasta el 8). Padrón, gasto y
vehículos sí siguieron al día, porque los extrae la computadora en el país.

**Diagnóstico (verificado el 2026-12-21).**
- Desde Costa Rica, la misma corrida (`--fuentes sil`) terminó bien en 48 s
  y trajo actas hasta el 16 de diciembre.
- El certificado del SIL+ y el intermedio guardado (ADR-024) siguen
  válidos: no era TLS.
- Desde servidores de chequeo en Estados Unidos, Portugal, Turquía, Irán y
  Rusia, una conexión TCP al puerto 443 de `produccion.asamblea.go.cr` se
  queda colgada, igual que a `www.asamblea.go.cr`; a `github.com`, desde
  los mismos servicios, responde. **La Asamblea aplicó al SIL+ el mismo
  bloqueo geográfico que ya tenía el SharePoint.**

**Decisión.**
- La tarea programada de la computadora en el país corre
  `--fuentes todas --completo --subir`: actas incluidas. Sus commits pasan a
  llamarse «Datos (Costa Rica):»; los viejos «Datos (SharePoint):» se siguen
  reconociendo como propios.
- `.github/workflows/actualizar.yml` ya no tiene cron: solo publica con cada
  push. Su job de extracción queda para lanzarlo a mano si el SIL+ vuelve a
  responder al exterior. Así se acaban los correos de falla diarios.
- `--forzar` permite una corrida manual el mismo día en que la tarea ya
  subió los datos.
- **Consecuencia:** el sitio depende por completo de esa computadora. Si no
  corre, todo queda con la fecha de su última extracción, visible en la
  cabecera. El aviso «requiere atención» que la nube abría como issue ahora
  vive solo en la bitácora local (`data/bitacora/`).
- La alternativa gratuita de un Worker de Cloudflare ya se había descartado
  (ADR-024: corre fuera del país). Un servidor en Costa Rica no es gratis.
