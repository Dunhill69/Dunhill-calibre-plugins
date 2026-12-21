#!/usr/bin/env python
# -*- coding: utf-8 -*-

__license__ = 'GPL v3'
__copyright__ = '2026, Dunhill'

"""Help sheet: every setting of Calibre Skins explained, in Spanish or
English depending on calibre's interface language."""

from qt.core import QDialog, QDialogButtonBox, QTextBrowser, QVBoxLayout

try:
    load_translations()
except NameError:
    pass


HELP_ES = '''
<h1>Calibre Skins · Ayuda</h1>
<p>Calibre Skins le pone una "máscara" cosmética a la interfaz de calibre: cambia cómo se ven
las ventanas, los botones y las vistas principales. <b>No modifica tu biblioteca</b> (base de
datos, libros, portadas, metadatos ni notas) ni los archivos de calibre, y no se conecta a
internet. Con <i>Sin máscara</i> calibre vuelve a verse como siempre, al instante.</p>

<p><b>Contenido:</b>
<a href="#inicio">Para empezar</a> ·
<a href="#menu">Menú y Vistas</a> ·
<a href="#editor">El editor</a> ·
<a href="#colores">Colores</a> ·
<a href="#forma">Forma</a> ·
<a href="#explorador">Explorador de etiquetas</a> ·
<a href="#detalles">Detalles del libro</a> ·
<a href="#lista">Lista de libros</a> ·
<a href="#portadas">Navegador de portadas</a> ·
<a href="#avanzado">Avanzado</a> ·
<a href="#paginas">Ficha del libro y Página del autor</a> ·
<a href="#angosto">Paneles angostos</a> ·
<a href="#inicio_calibre">Pantalla de inicio</a> ·
<a href="#problemas">Si algo falla</a></p>

<h2 id="inicio"><a name="inicio"></a>Para empezar</h2>
<ul>
<li>Tocá el botón de Calibre Skins en la barra de herramientas y elegí una máscara del menú.
Las de <b>"Con la paleta de calibre"</b> usan los colores de la paleta que tengas aplicada;
las <b>"Salas de color"</b> traen colores propios.</li>
<li>Para ajustar a tu gusto, abrí <b>Personalizar máscara...</b>. Los cambios se ven en vivo;
<b>Aceptar</b> los guarda y <b>Cancelar</b> vuelve todo como estaba.</li>
<li>Si mantenés apretada la tecla <b>Mayús (Shift)</b> mientras calibre arranca, abre sin la máscara.</li>
</ul>

<h2 id="menu"><a name="menu"></a>Menú y Vistas</h2>
<ul>
<li><b>Menú del botón:</b> la paleta aplicada en calibre (solo informativo), las máscaras,
tus máscaras guardadas, <i>Sin máscara</i>, <i>Personalizar máscara...</i>, esta ayuda y
<i>Acerca de</i>.</li>
<li><b>Vistas</b> (en el panel <i>Distribución</i> de calibre, abajo a la derecha):
<i>Ficha del libro</i>, <i>Página del autor</i>, <i>Solo detalles</i> (oculta el explorador de
etiquetas y las portadas; otro clic los vuelve a mostrar), el cambio rápido de <i>CSS del detalle
del libro</i> y las máscaras.</li>
</ul>

<h2 id="editor"><a name="editor"></a>El editor</h2>
<p>Tres columnas que podés ensanchar arrastrando los separadores:</p>
<ul>
<li><b>Máscaras:</b> la lista de máscaras. <i>Guardar como...</i> guarda la configuración actual
con un nombre; <i>Borrar</i>, <i>Importar...</i> y <i>Exportar...</i> manejan tus máscaras guardadas;
<i>Usar sin máscara</i> quita la máscara.</li>
<li><b>Ajustes:</b> las pestañas Colores, Forma, Vistas y Avanzado.</li>
<li><b>Vista previa:</b> controles de muestra y pestañas con el detalle del libro, la lista de
libros y el explorador de etiquetas, con un libro de ejemplo.</li>
</ul>

<h2 id="colores"><a name="colores"></a>Colores</h2>
<ul>
<li><b>Paleta aplicada en calibre:</b> el nombre de la paleta en uso (de Palette Switcher o de
Preferencias &gt; Apariencia) y el modo claro u oscuro. Solo informativo: la paleta y el modo
se cambian con Palette Switcher o en las preferencias de calibre.</li>
<li><b>Sala de color:</b> de dónde salen los colores. <i>Paleta de calibre</i> usa la paleta
aplicada; las <i>salas</i> (Nogal, Brezo, Tintero, Malva, Pizarra, Lino, Porcelana, Pradera)
traen sus propios colores; también podés elegir una paleta importada o tus colores
personalizados. <i>Importar paleta...</i> agrega archivos <code>.calibre-palette</code>.</li>
<li><b>Color de acento:</b> <i>El de la paleta</i> (o el de la sala) usa el acento que define la
paleta; si la paleta no tiene acento propio, usa su color de selección. <i>Elegido por mí</i>
activa el botón de color para elegir otro. Tu acento cambia solo el acento: con la paleta de
calibre, las filas seleccionadas siguen usando el color de selección de la paleta.</li>
<li><b>Fondo de las ventanas:</b> <i>Color de la sala</i> o <i>Gris, con los paneles en el color de
la sala</i>, que hace resaltar los paneles como tarjetas redondeadas.</li>
<li><b>Personalizar colores...:</b> cambia uno por uno los colores de la máscara (fondo, paneles,
texto, bordes, acento...).</li>
<li><b>Seguir los cambios de paleta de calibre:</b> si aplicás otra paleta (o cambiás de modo),
la máscara toma esos colores. Gana el último cambio: si usabas una sala, la máscara pasa a la
paleta nueva y conserva la forma y las vistas.</li>
</ul>

<h2 id="forma"><a name="forma"></a>Forma</h2>
<ul>
<li><b>Forma base:</b> redondeada, suave, píldora, plana, clásica, compacta o <b>cristal</b>. Al tocar
cualquier medida pasa a <i>Personalizada</i>.</li>
<li><b>Cristal:</b> botones, pestañas, barra de herramientas, deslizadores, casillas y la selección de la lista
como vidrio esmerilado: cuerpo translúcido iluminado desde arriba, canto brillante y un resplandor al pie.
Todos los colores salen de tu paleta. Se luce más con el <b>fondo de las ventanas</b> en <i>degradado suave
con los colores de la paleta</i>. Es un vidrio pintado: Qt no puede desenfocar lo que hay detrás.</li>
<li><b>Redondeo de esquinas, relleno de los botones, grosor del borde y ancho de las barras de
desplazamiento.</b></li>
<li><b>Botones, Barra de herramientas, Pestañas, Campos de texto y Barras de desplazamiento:</b>
el estilo de cada uno.</li>
<li><b>Fuente propia:</b> una fuente para botones, menús, campos y etiquetas.</li>
</ul>

<h2 id="explorador"><a name="explorador"></a>Explorador de etiquetas</h2>
<ul>
<li><b>Aspecto:</b> <i>Tarjeta</i> o <i>Aspecto normal de calibre</i> (sin cambios).</li>
<li><b>Contadores:</b> junto al nombre "Autores (463)", en una pastilla o a la derecha.</li>
<li><b>Altura de las filas</b>, <b>Mostrar un título arriba</b>, <b>Buscador arriba, siempre visible</b>,
<b>barra de acento en la fila seleccionada</b> y <b>flechas finas</b>.</li>
<li><b>Selección:</b> de cristal con la forma base Cristal y lisa con las demás, o siempre de cristal, o
siempre lisa. La lista de libros tiene la misma opción.</li>
<li><b>Íconos propios para las categorías</b> y <b>Estilo de íconos:</b> línea fina, duotono
(relleno con el acento) o insignias de color. Los íconos que elegiste vos en calibre se
respetan.</li>
</ul>

<h2 id="detalles"><a name="detalles"></a>Detalles del libro</h2>
<ul>
<li><b>Aspecto:</b> <i>Tarjeta</i> (fondo redondeado) o <i>Aspecto normal de calibre</i>, que deja el panel como
viene de fábrica y desactiva todo lo de abajo.</li>
<li><b>Estilo moderno para los campos y los comentarios:</b> tiene que estar marcado para que
funcionen la disposición, las etiquetas en pastillas, la alineación y el CSS. Desmarcado, el
texto queda como lo arma calibre.</li>
<li><b>Título y autores como encabezado:</b> para la disposición <i>Lista de campos</i>.</li>
<li><b>Sinopsis alineada a la izquierda:</b> evita los huecos del texto justificado en un panel
angosto. Lo centrado se mantiene; el libro no se modifica.</li>
<li><b>Disposición:</b>
 <ul>
 <li><i>Lista de campos:</i> la más compacta, ideal para paneles angostos.</li>
 <li><i>Tarjetas:</i> encabezado y tarjetas de detalles, formatos y sinopsis.</li>
 <li><i>Ficha de catálogo:</i> serif y renglones, como las fichas de biblioteca.</li>
 <li><i>Revista:</i> barra de acento, letra capital y la sinopsis como protagonista.</li>
 <li><i>Mosaico:</i> los datos en baldosas y una banda con la serie.</li>
 <li><i>Página, como la ficha del libro:</i> pasa el panel debajo de la lista (distribución
 estrecha de calibre) y lo devuelve al elegir otra disposición. Con el panel a la derecha se ve
 como <i>Tarjetas</i>.</li>
 </ul></li>
<li><b>Alineación de los datos:</b> <i>Automática</i> (la mejor para cada disposición),
<i>Todo a la izquierda</i>, <i>Valores a la derecha</i> o <i>Como calibre</i> (nombres a la
derecha).</li>
<li><b>Etiquetas:</b> pastillas redondeadas (suaves o en el color de acento), pastillas,
#etiquetas, separadas por puntos o normales.</li>
<li><b>Estrellas de calificación</b>, <b>Fuente</b> y <b>Tamaño de la sinopsis</b>,
<b>Sombra de la portada</b>.</li>
<li><b>Número de serie:</b> el «II de» del mismo color que el nombre de la serie, o en el color de acento, del
texto o suave. Siempre con los colores de tu paleta.</li>
<li><b>CSS personalizado...:</b> tu biblioteca de estilos CSS con nombre. A la izquierda la lista
(Nuevo, Duplicar, Renombrar, Eliminar, Importar, Exportar), a la derecha el editor con
<i>Insertar ejemplo</i> y <i>Aplicar</i> para verlo en vivo. Se aplica después de los estilos de la
máscara, así que tiene prioridad. El panel de calibre entiende un CSS reducido: colores, fondos,
fuentes, márgenes, relleno y bordes de tabla; no hay esquinas redondeadas ni sombras.
Desde <i>Vistas &gt; CSS del detalle del libro</i> cambiás de estilo con un clic.</li>
</ul>
<p>Si usás otro complemento para dar estilo a los detalles del libro (por ejemplo Calibre CSS),
desmarcá el estilo moderno para que no se mezclen.</p>

<h2 id="lista"><a name="lista"></a>Lista de libros</h2>
<ul>
<li><b>Aspecto:</b> <i>Tarjeta</i> o <i>Aspecto normal de calibre</i>.</li>
<li><b>Selección suave</b> (con el color de selección de la paleta), <b>barra de acento</b> en las
filas seleccionadas y <b>resaltado de la fila</b> bajo el mouse.</li>
<li><b>Títulos de columna:</b> pastillas, limpios o los de calibre. <b>Tamaño de la pastilla:</b>
chica, normal o grande. <b>Alineación del título:</b> centrado, a la izquierda o a la derecha.</li>
<li><b>Títulos de dos o más palabras en dos líneas.</b> Si la columna es angosta, el título se
abrevia con "...".</li>
<li><b>Esquinas redondeadas.</b> Los colores de tus reglas de colores de columnas se respetan.</li>
<li><b>Barra de desplazamiento.</b> Un clic en la barra de la lista salta directo a ese lugar: clic arriba de todo
para volver al principio de la lista.</li>
<li><b>Selección y resaltado como bandas redondeadas.</b> La fila elegida y la fila bajo el ratón se ven como
bandas redondeadas con un pequeño margen, y la barra de acento queda dentro de la banda.</li>
<li><b>Tablas y selección redondeadas también en los diálogos.</b> Las listas de ventanas como
<i>Complementos de usuario</i> o <i>Preferencias</i> llevan recuadro redondeado y la selección como banda redondeada.
Los marcos exteriores de las ventanas los dibuja el sistema (en Linux Mint: Configuración del sistema &gt; Temas &gt;
Bordes de ventana).</li>
</ul>

<h2 id="portadas"><a name="portadas"></a>Navegador de portadas</h2>
<ul>
<li><b>Mostrar:</b> <i>Portadas</i> (el navegador de calibre) o <i>Estante de lomos</i>, que ocupa
ese recuadro con los libros de la lista como lomos en una repisa. Clic en un lomo selecciona el
libro, doble clic lo abre; la rueda del mouse o la barra de la repisa desplazan el estante, y
al elegir un libro en la lista el estante va hasta él. <b>Títulos en los lomos</b> escribe el
título de costado. <b>Los lomos muestran</b> una franja de la portada, el color de la portada o colores lisos.
<b>Al pasar el mouse</b> (con una breve espera) el lomo puede mostrar la portada de frente (los demás
se corren para hacerle lugar), solo levantarse o no hacer nada; <b>Al hacer clic</b> elige si un clic
selecciona el libro o lo abre directamente. También podés elegir <b>lomos de distintas alturas</b>, <b>lomos redondeados
arriba</b>, <b>Repisas:</b> un estante largo o <i>varias repisas según la altura</i> (al agrandar el recuadro
aparecen más repisas en lugar de estirarse los lomos, y se recorre hacia abajo), el <b>ancho de los lomos</b>
(normal, angostos, anchos o muy anchos), la <b>portada abierta</b> con varias repisas (del alto de su repisa o
<i>más grande, sobre la repisa de arriba</i>, para leerla mejor), el <b>fondo del
estante</b> (oscuro, colores de la máscara o madera clara) y un
<b>indicador de estado</b>: un punto de color al pie de cada lomo, según la columna "Leído"
(detectada sola) o cualquier columna tuya de sí/no o de lista de valores (leído verde, leyendo
azul, quiero leer ámbar, abandonado rojo). Los efectos de abajo son para las portadas.</li>
<li><b>Foco:</b> suave, marcado o sin foco (como en calibre).</li>
<li><b>Brillo:</b> sin brillo, con el color de acento o con un color a elección;
<b>Intensidad del brillo:</b> suave, media o marcada.</li>
<li><b>Esquinas redondeadas.</b> Con foco, brillo y esquinas apagados queda el aspecto de calibre.</li>
</ul>

<h2 id="avanzado"><a name="avanzado"></a>Avanzado</h2>
<p>Una hoja de estilos Qt (QSS) propia que se agrega después de la máscara, para retocar
cualquier parte de la interfaz, por ejemplo <code>QPushButton { font-weight: bold; }</code>.
<i>Ver la hoja de estilo generada...</i> muestra el estilo completo que arma la máscara.</p>

<h2 id="paginas"><a name="paginas"></a>Ficha del libro y Página del autor</h2>
<ul>
<li>Se abren desde <i>Vistas</i>, en una ventana aparte que no cambia la ventana principal.</li>
<li><b>Ficha del libro:</b> portada, Abrir libro, Editar metadatos, Mostrar en la biblioteca,
serie, título, autor, estrellas, sinopsis con "Mostrar más", etiquetas, tarjetas de detalles,
formatos y enlaces, y las pestañas Más de la serie, Del autor y Libros similares.</li>
<li><b>Página del autor:</b> la foto y la biografía salen de la nota del autor de calibre (clic
derecho sobre el autor en el explorador de etiquetas &gt; Crear nota). Con una columna sí/no
llamada "Leído" muestra "Has leído X de Y". Pestañas Libros y Series.</li>
<li><b>Seguir el libro seleccionado:</b> la ficha cambia cuando elegís otro libro en calibre.
<b>Atrás</b> vuelve a la página anterior.</li>
<li>Necesitan Qt WebEngine, que viene en las versiones oficiales de calibre.</li>
</ul>

<h2 id="angosto"><a name="angosto"></a>Consejos para paneles angostos</h2>
<ul>
<li>Detalles del libro: <i>Lista de campos</i> con alineación <i>Automática</i> o <i>Como calibre</i>,
y la sinopsis alineada a la izquierda.</li>
<li>Para el texto original de calibre, desmarcá el estilo moderno; para no tocar el panel en
absoluto, poné el Aspecto en <i>Aspecto normal de calibre</i>.</li>
<li>Lista de libros: pastillas <i>chicas</i>, títulos <i>a la izquierda</i> y, si querés columnas
angostas, desmarcá los títulos en dos líneas.</li>
</ul>

<h2 id="inicio_calibre"><a name="inicio_calibre"></a>Pantalla de inicio</h2>
<ul>
<li>Se elige desde el menú del botón, en <b>Pantalla de inicio...</b>, o desde la configuración del complemento.</li>
<li><b>La de calibre</b> no cambia nada. <b>La clásica de calibre 1.46</b> trae de vuelta la imagen de los
libros que calibre usaba hasta la serie 1.x. <b>Una imagen mía</b> usa la que elijas: se guarda una copia en la
carpeta de configuración de calibre, así que podés mover o borrar el archivo original.</li>
<li><b>Una tarjeta con los libros y el número de versión</b> es una tarjeta en los colores de calibre, al estilo
de la de calibre 7: los libros sin fondo en una columna oscura, la banda con el título, los mensajes de carga
y el número de la versión de calibre (9, 10...) en grande. Con <b>Mostrar la versión</b> agrega la versión
completa junto al título.</li>
<li>Como en la 1.46, la imagen flota sobre el escritorio y calibre escribe encima sus mensajes de carga. Podés
elegir el color del texto (negro o blanco) y si va arriba a la izquierda o abajo al centro. Un PNG con fondo
transparente queda flotando; las imágenes muy grandes se achican para que entren en la pantalla.</li>
<li><b>Mostrar la versión de calibre</b> escribe la versión que está arrancando (por ejemplo "calibre 9.19"),
chica, en la esquina superior derecha de la imagen y en el color del texto.</li>
<li><b>Probar</b> la muestra unos segundos sin reiniciar calibre.</li>
<li>No aparece si mantenés apretada <b>Mayús</b> al arrancar, si elegís <i>Sin máscara</i> o si está
desactivada la opción de calibre <i>Mostrar pantalla de inicio al arrancar</i> (Apariencia → Interfaz principal).</li>
</ul>

<h2 id="problemas"><a name="problemas"></a>Si algo falla</h2>
<ul>
<li>Elegí <i>Sin máscara</i> en el menú, o arrancá calibre con <b>Mayús (Shift)</b> apretada.</li>
<li>Para reportar un problema: Preferencias &gt; Reiniciar en modo de depuración, repetí el
problema y enviá el registro con una captura, contando qué máscara o paleta usás y tu sistema
operativo.</li>
<li>El complemento guarda solo sus propios ajustes (<code>plugins/calibre_skins.json</code> en la
carpeta de configuración de calibre) y una pequeña caché de imágenes que dibuja.</li>
</ul>

<p style="color: gray">La idea visual y las vistas Ficha del libro y Página del autor están
inspiradas en el complemento Reading Nook de sornay.</p>
'''


HELP_EN = '''
<h1>Calibre Skins · Help</h1>
<p>Calibre Skins puts a cosmetic "skin" over calibre's interface: it changes how windows,
buttons and the main views look. <b>It does not modify your library</b> (database, books,
covers, metadata or notes) nor calibre's files, and it does not connect to the internet.
With <i>No skin</i> calibre looks as always, at once.</p>

<p><b>Contents:</b>
<a href="#start">Getting started</a> ·
<a href="#menu">Menu and Views</a> ·
<a href="#editor">The editor</a> ·
<a href="#colours">Colours</a> ·
<a href="#shape">Shape</a> ·
<a href="#tags">Tag browser</a> ·
<a href="#details">Book details</a> ·
<a href="#list">Book list</a> ·
<a href="#covers">Cover browser</a> ·
<a href="#advanced">Advanced</a> ·
<a href="#pages">Book page and Author page</a> ·
<a href="#narrow">Narrow panels</a> ·
<a href="#splash">Splash screen</a> ·
<a href="#problems">If something goes wrong</a></p>

<h2 id="start"><a name="start"></a>Getting started</h2>
<ul>
<li>Click the Calibre Skins button on the toolbar and choose a skin from the menu. Skins
<b>"With calibre's palette"</b> use the colours of the palette you have applied; <b>"Colour
rooms"</b> bring their own colours.</li>
<li>To fine-tune, open <b>Customize skin...</b>. Changes are shown live; <b>OK</b> keeps them
and <b>Cancel</b> puts everything back.</li>
<li>Hold <b>Shift</b> while calibre starts to open it without the skin.</li>
</ul>

<h2 id="menu"><a name="menu"></a>Menu and Views</h2>
<ul>
<li><b>Button menu:</b> the palette applied in calibre (information only), the skins, your
saved skins, <i>No skin</i>, <i>Customize skin...</i>, this help and <i>About</i>.</li>
<li><b>Views</b> (in calibre's <i>Layout</i> panel, bottom right): <i>Book page</i>,
<i>Author page</i>, <i>Details only</i> (hides the Tag browser and the covers; another click
brings them back), quick switch of the <i>Book details CSS</i>, and the skins.</li>
</ul>

<h2 id="editor"><a name="editor"></a>The editor</h2>
<p>Three columns you can widen by dragging the splitters:</p>
<ul>
<li><b>Skins:</b> the list of skins. <i>Save as...</i> saves the current settings under a name;
<i>Delete</i>, <i>Import...</i> and <i>Export...</i> handle your saved skins; <i>Use no skin</i>
removes the skin.</li>
<li><b>Settings:</b> the Colours, Shape, Views and Advanced tabs.</li>
<li><b>Preview:</b> sample controls and tabs with the book details, the book list and the Tag
browser, with a sample book.</li>
</ul>

<h2 id="colours"><a name="colours"></a>Colours</h2>
<ul>
<li><b>Palette applied in calibre:</b> the name of the palette in use (from Palette Switcher or
Preferences &gt; Look &amp; feel) and the light or dark mode. Information only: the palette and
the mode are changed in Palette Switcher or calibre's preferences.</li>
<li><b>Colour room:</b> where the colours come from. <i>calibre's palette</i> uses the applied
palette; the <i>rooms</i> (Walnut, Briar, Inkwell, Heather, Slate, Linen, Porcelain, Meadow)
bring their own colours; you can also choose an imported palette or your custom colours.
<i>Import palette...</i> adds <code>.calibre-palette</code> files.</li>
<li><b>Accent colour:</b> <i>From the palette</i> (or the room) uses the accent the palette
defines; if the palette has no accent of its own, its selection colour. <i>Chosen by me</i>
enables the colour button to pick another one. Your accent changes only the accent: with
calibre's palette, selected rows keep the palette's selection colour.</li>
<li><b>Window background:</b> <i>Room colour</i> or <i>Grey, with the panels in the room
colour</i>, which makes the panels stand out as rounded cards.</li>
<li><b>Customize colours...:</b> change the skin's colours one by one (background, panels,
text, borders, accent...).</li>
<li><b>Follow calibre's palette changes:</b> when you apply another palette (or switch mode),
the skin takes those colours. The last change wins: if you were using a room, the skin moves
to the new palette and keeps its shape and views.</li>
</ul>

<h2 id="shape"><a name="shape"></a>Shape</h2>
<ul>
<li><b>Base shape:</b> rounded, soft, pill, flat, classic, compact or <b>glass</b>. Changing any measure
switches it to <i>Custom</i>.</li>
<li><b>Glass:</b> buttons, tabs, toolbar, sliders, check boxes and the book list selection as frosted glass:
a translucent body lit from the top, a bright rim and a glow at the foot. Every colour comes from your
palette. It looks best with the <b>window background</b> set to <i>soft gradient in the palette colours</i>.
It is painted glass: Qt cannot blur what lies behind.</li>
<li><b>Corner radius, button padding, border width, scrollbar width.</b></li>
<li><b>Buttons, Toolbar, Tabs, Text fields and Scrollbars:</b> the style of each.</li>
<li><b>Own font:</b> a font for buttons, menus, fields and labels.</li>
</ul>

<h2 id="tags"><a name="tags"></a>Tag browser</h2>
<ul>
<li><b>Look:</b> <i>Card</i> or calibre's own (unchanged).</li>
<li><b>Counts:</b> next to the name "Authors (463)", in a pill or on the right.</li>
<li><b>Row height</b>, <b>title on top</b>, <b>find box on top, always visible</b>,
<b>accent bar on the selected row</b> and <b>thin arrows</b>.</li>
<li><b>Selection:</b> glass with the Glass base shape and plain with the others, or always glass, or always
plain. The book list has the same option.</li>
<li><b>Own icons for the categories</b> and <b>Icon style:</b> thin line, duotone (filled with
the accent) or colour badges. Icons you chose yourself in calibre are kept.</li>
</ul>

<h2 id="details"><a name="details"></a>Book details</h2>
<ul>
<li><b>Look:</b> <i>Card</i> (rounded background) or <i>calibre</i>, which leaves the panel as it
comes and disables everything below.</li>
<li><b>Modern style for the fields and comments:</b> must be on for the layout, tag pills,
alignment and CSS to work. Off, the text is as calibre builds it.</li>
<li><b>Title and authors as a header:</b> for the <i>List of fields</i> layout.</li>
<li><b>Synopsis aligned left:</b> avoids the gaps of justified text in a narrow panel. Centred
text is kept; the book is not modified.</li>
<li><b>Layout:</b>
 <ul>
 <li><i>List of fields:</i> the most compact, best for narrow panels.</li>
 <li><i>Cards:</i> header and cards for details, formats and synopsis.</li>
 <li><i>Catalog card:</i> serif and ruled lines, like library index cards.</li>
 <li><i>Magazine:</i> accent bar, drop cap and the synopsis in the lead.</li>
 <li><i>Mosaic:</i> data tiles and a series band.</li>
 <li><i>Page, like the Book page:</i> moves the panel below the book list (calibre's narrow
 layout) and puts it back when you choose another layout. With the panel on the right it looks
 like <i>Cards</i>.</li>
 </ul></li>
<li><b>Data alignment:</b> <i>Automatic</i> (the best for each layout), <i>Everything left</i>,
<i>Values on the right</i> or <i>Like calibre</i> (names on the right).</li>
<li><b>Tags:</b> rounded pills (soft or in the accent colour), pills, #hashtags, separated by
dots or plain.</li>
<li><b>Rating stars</b>, <b>Synopsis font</b> and <b>size</b>, <b>Cover shadow</b>.</li>
<li><b>Series number:</b> the "II of" in the same colour as the series name, or in the accent, text or soft
colour. Always in your palette's colours.</li>
<li><b>Custom CSS...:</b> your library of named CSS styles. On the left the list (New,
Duplicate, Rename, Delete, Import, Export), on the right the editor with <i>Insert example</i>
and <i>Apply</i> to see it live. It is applied after the skin's styles, so it wins. calibre's
panel understands a reduced CSS: colours, backgrounds, fonts, margins, padding and table
borders; no rounded corners or shadows. From <i>Views &gt; Book details CSS</i> you switch styles
with one click.</li>
</ul>
<p>If you style the Book details with another plugin (for example Calibre CSS), turn off the
modern style so the two do not mix.</p>

<h2 id="list"><a name="list"></a>Book list</h2>
<ul>
<li><b>Look:</b> <i>Card</i> or calibre's own.</li>
<li><b>Soft selection</b> (in the palette's selection colour), <b>accent bar</b> on the
selected rows and <b>row highlight</b> under the mouse.</li>
<li><b>Column titles:</b> pills, clean or calibre's. <b>Title pill size:</b> small, normal or
large. <b>Title alignment:</b> centred, left or right.</li>
<li><b>Titles of two or more words on two lines.</b> When the column is narrow the title is
shortened with "...".</li>
<li><b>Rounded corners.</b> The colours of your own column colouring rules are kept.</li>
<li><b>Scroll bar.</b> A click on the list's scroll bar jumps straight to that spot: click at the very top to go
back to the start of the list.</li>
<li><b>Selection and highlight as rounded bands.</b> The selected row and the row under the mouse show as
rounded bands with a small margin, and the accent bar sits inside the band.</li>
<li><b>Rounded tables and selection in dialogs too.</b> Lists in windows such as <i>User plugins</i> or
<i>Preferences</i> get a rounded box and a rounded selection band. The outer window frames are drawn by the
operating system (on Linux Mint: System Settings &gt; Themes &gt; Window borders).</li>
</ul>

<h2 id="covers"><a name="covers"></a>Cover browser</h2>
<ul>
<li><b>Show:</b> <i>Covers</i> (calibre's cover browser) or <i>Shelf of spines</i>, which fills
that area with the books of the list as spines on a shelf. Click a spine to select the book,
double click to open it; the mouse wheel or the bar on the shelf scroll it, and selecting a
book in the list brings the shelf to it. <b>Titles along the spines</b> writes the title
sideways. <b>Spines show</b> a slice of the cover, the colour of the cover or plain colours.
<b>Under the mouse</b> (after a short pause) a spine can show its cover from the front (the others move
aside), just lift, or do nothing; <b>Click on a spine</b> chooses whether a click selects the book
or opens it at once. You can also choose <b>spines of different heights</b>, <b>rounded heads</b>, <b>Shelves:</b> one long shelf or <i>several shelves as the height allows</i> (a taller area adds
shelves instead of stretching the spines, and scrolls down), the <b>width of the spines</b> (normal, narrow, wide
or very wide), the <b>opened cover</b> with several shelves (as high as its shelf or <i>larger, over the shelf
above</i>, easier to read), the <b>shelf background</b> (dark, skin colours or light wood) and a <b>status indicator</b>: a
coloured dot at the foot of each spine from the "Read" column (found automatically) or any
yes/no or list-of-values column of yours (read green, reading blue, want to read amber,
abandoned red). The effects below are for the covers.</li>
<li><b>Spotlight:</b> soft, strong or none (as in calibre).</li>
<li><b>Floor light:</b> none, in the accent colour or a colour of your choice;
<b>Light strength:</b> soft, medium or strong.</li>
<li><b>Rounded corners.</b> With spotlight, light and corners off, calibre's look stays.</li>
</ul>

<h2 id="advanced"><a name="advanced"></a>Advanced</h2>
<p>Your own Qt stylesheet (QSS), added after the skin, to fine-tune any part of the interface,
for example <code>QPushButton { font-weight: bold; }</code>. <i>View the generated
stylesheet...</i> shows the full style the skin builds.</p>

<h2 id="pages"><a name="pages"></a>Book page and Author page</h2>
<ul>
<li>Opened from <i>Views</i>, in a separate window that leaves the main window unchanged.</li>
<li><b>Book page:</b> cover, Open book, Edit metadata, Show in library, series, title,
author, stars, synopsis with "Show more", tags, detail cards, formats and links, and the tabs
More in the series, By the author and Similar books.</li>
<li><b>Author page:</b> the photo and biography come from calibre's author note (right click
the author in the Tag browser &gt; Create note). With a yes/no column called "Read" it shows
"You have read X of Y". Books and Series tabs.</li>
<li><b>Follow the selected book:</b> the page changes when you select another book in calibre.
<b>Back</b> returns to the previous page.</li>
<li>They need Qt WebEngine, which calibre's official builds include.</li>
</ul>

<h2 id="narrow"><a name="narrow"></a>Tips for narrow panels</h2>
<ul>
<li>Book details: <i>List of fields</i> with <i>Automatic</i> or <i>Like calibre</i>
alignment, and the synopsis aligned left.</li>
<li>For calibre's original text, turn off the modern style; to leave the panel completely
untouched, set its Look to <i>calibre</i>.</li>
<li>Book list: <i>small</i> pills, titles <i>left</i> and, for narrow columns, turn off titles
on two lines.</li>
</ul>

<h2 id="splash"><a name="splash"></a>Splash screen</h2>
<ul>
<li>Chosen from the button's menu, in <b>Splash screen...</b>, or from the plugin's settings.</li>
<li><b>calibre's own</b> changes nothing. <b>The classic one of calibre 1.46</b> brings back the books
calibre showed up to the 1.x series. <b>An image of mine</b> uses the one you pick: a copy is kept in calibre's
settings folder, so the original file can be moved or deleted.</li>
<li><b>A card with the books and the version number</b> is a card in calibre's colours, in the style of calibre
7's: the books without their background in a dark column, the title band, the loading messages and calibre's
major version (9, 10...) as a large number. <b>Show calibre's version</b> adds the full version next to the
title.</li>
<li>As in 1.46, the image floats on the desktop and calibre writes its loading messages on it. The text can be
black or white, top left or bottom centred. A PNG with a transparent background floats; very large images are
made smaller to fit the screen.</li>
<li><b>Show calibre's version</b> writes the version that is starting (for example "calibre 9.19") small in the
top right corner of the image, in the text colour.</li>
<li><b>Try it</b> shows it for a few seconds without restarting calibre.</li>
<li>It does not show when Shift is held while calibre starts, with <i>No skin</i>, or when calibre's
<i>Show splash screen at startup</i> (Look &amp; feel → Main interface) is off.</li>
</ul>

<h2 id="problems"><a name="problems"></a>If something goes wrong</h2>
<ul>
<li>Choose <i>No skin</i> in the menu, or start calibre holding <b>Shift</b>.</li>
<li>To report a problem: Preferences &gt; Restart in debug mode, repeat the problem and send the
log with a screenshot, saying which skin or palette you use and your operating system.</li>
<li>The plugin saves only its own settings (<code>plugins/calibre_skins.json</code> in calibre's
configuration folder) and a small cache of images it draws.</li>
</ul>

<p style="color: gray">The visual idea and the Book page and Author page views are inspired by
the Reading Nook plugin by sornay.</p>
'''


def help_html():
    try:
        from calibre.utils.localization import get_lang
        lang = (get_lang() or '').lower()
    except Exception:
        lang = ''
    return HELP_ES if lang.startswith('es') else HELP_EN


class HelpDialog(QDialog):

    def __init__(self, parent=None):
        QDialog.__init__(self, parent)
        self.setWindowTitle(_('Calibre Skins help'))
        l = QVBoxLayout(self)
        tb = QTextBrowser(self)
        tb.setOpenExternalLinks(True)
        tb.setOpenLinks(True)
        tb.document().setDefaultStyleSheet(
            'h1 { font-size: x-large; } h2 { font-size: large; margin-top: 16px; } '
            'li { margin-bottom: 4px; } code { font-family: monospace; }')
        tb.setHtml(help_html())
        l.addWidget(tb, 1)
        bb = QDialogButtonBox(QDialogButtonBox.StandardButton.Close, self)
        bb.rejected.connect(self.reject)
        bb.accepted.connect(self.accept)
        l.addWidget(bb)
        self.resize(720, 760)


_dialog = None


def show_help(parent=None):
    """Non-modal, so it can stay open next to the editor."""
    global _dialog
    try:
        if _dialog is not None and _dialog.isVisible():
            _dialog.raise_()
            _dialog.activateWindow()
            return
    except Exception:
        pass
    _dialog = HelpDialog(parent)
    _dialog.show()
