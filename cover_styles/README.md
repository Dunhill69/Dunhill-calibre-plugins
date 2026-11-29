# Cover Styles

A calibre plugin that generates a new cover in a classic book-design style and assigns it to the selected book(s).

**Idioma de la interfaz / Interface language:** Inglés y español / English and Spanish

> calibre shows the plugin in the language of its own interface.
> Translators: use `translations/messages.pot` to create a new `.po` file (for example with Poedit) and send it to me.

## Styles

- **Tela clásica** (*Classic cloth*) – cloth texture with a repeating metallic-foil pattern (diamonds, dots, leaves, stars, scales, art-deco fans, flowers, waves, crosses, lattice) and the title in a label (rectangle, oval or full band).
- **Tres bandas** (*Three bands*) – the 1940s paperback look: coloured bands at top and bottom, title on the white middle band. Includes the classic genre colour palette.
- **Moderno minimalista** (*Minimalist modern*) – solid colour, left-aligned sans-serif type, collection text and series number at the bottom.
- **Monarcas** (*Monarchs*) – cream background, round medallion with the book's current cover in sepia, large serif title.
- **Coleccionista dorado** (*Golden collector*) – dark cover with a double gold frame, corner ornaments and the current cover engraved in gold inside an oval.

- **Banda sobre la ilustración** (*Band over the artwork*) – the book's current cover full-bleed, with title and author on a translucent band (colour, opacity and position adjustable).
- **Editorial con franja lateral** (*Publisher style with side strip*) – the current cover full-bleed with a vertical spine strip (rotated text), a top band with a label, and author/title at the top left.
- **Sello sobre la portada** (*Stamp over the cover*) – keeps the book's original cover untouched and adds your own marks on top — ribbon and seal, ribbon only or seal only: a diagonal corner ribbon with text (any corner, any colour) and a seal with text or your own PNG/SVG logo, in six possible positions. The default texts are neutral (“My library” and “EX LIBRIS”); replace them with the name of your library or group. *Automatic* placement analyses each cover and puts the seal and the ribbon where there is the least detail (avoiding the title and author printed on the cover); a click on the preview moves the seal for that book only, and an optional automatic colour switches the seal (or a one-colour logo) between white and black depending on the background.
- **Ilustración enmarcada** (*Framed artwork*) – pale background, author and a thin rule at the top, a large italic title with an optional subtitle (an award, or any calibre template such as `{series}`), the current cover framed in the lower half and the collection at the foot.
- **Mis plantillas** (*My templates*) – your own designs: pick any background image (PNG/JPG) and draw, with the mouse, the zones for the title, author, series, a free text and the book's current cover (colour, sepia or B&W; rectangle or oval; optionally *under* a transparent frame). Each zone has its own font, size, colour, alignment, spacing, uppercase and shadow. Templates can be duplicated and exported/imported as ZIP files to share them. A sample template (green, white and gold frame) is installed the first time.

### Hardcover finish

An optional *Acabado → Efecto tapa dura* adds a hardcover look (spine edge, hinge groove and soft shading) to any style, with three strengths and a right-to-left option. It is drawn procedurally with gradients; no images or code from other plugins are used.

### Rounded corners

*Acabado → Rounded corners* trims the cover like reading apps do (larger corners on the right, smaller on the spine side), over a transparent background, the cover grid colour or a chosen colour. Combined with the hardcover effect it gives the “bookshelf” look.

### 3D book

*Acabado → Present as a 3D book* turns the generated cover into the picture of a hardcover book seen at an angle, with spine, page block and shadow. Angle, thickness, spine (classic with raised bands and gold lettering, with title, continuing the artwork, or plain), background (cover grid colour, transparent PNG or a chosen colour) and shadow can be adjusted. It uses the 3D engine of my **3D Cover** plugin.

### Inside the book

*General → Inside the book* offers three choices:

- **Don't touch the book files** (default): only the library cover changes.
- **Add an ex libris page**: a new page with just the ribbon and seal (or your logo) on a white background is added to the EPUB/KEPUB, after the cover or as the first page. The book's own cover is not changed, applying again replaces the page instead of duplicating it, and *Restore original cover* removes it. Use *Preview the ex libris page…* to see it first.
- **Replace the cover inside the book**: calibre embeds the metadata in EPUB, KEPUB and AZW3, so the new cover becomes the first page.

None of them creates an `ORIGINAL_EPUB` copy.

### Importing Generate Cover presets

*Mis plantillas → Importar…* also accepts settings exported from the **Generate Cover** plugin by kiwidude (Grant Drake), such as the ones shared in the MobileRead thread *[Custom Covers] Blanks, Templates*. ZIP files (even ZIPs inside ZIPs) or a loose `.json` next to its images are supported; every saved setting becomes a template, SVG backgrounds are converted to PNG, and the title/author/series/custom-text/image layout is recreated as editable zones. Custom text and series format accept calibre's template language.

This is an independent conversion of the settings file format; no Generate Cover code is used. Templates imported this way remain the work of their authors — please credit them when you share covers made with them.

The designs are inspired by classic collections; the plugin does not use any publisher's logos or trademarks.

## Features

- Live preview, style thumbnails and colour palettes for every style.
- Custom colours, fonts, collection text, uppercase titles and optional series line.
- Edit the title/author shown on the cover without touching the metadata.
- Apply to one book or to all selected books (optionally varying the palette per book).
- Backs up the original cover before replacing it, with a **Restore original cover** button.
- Export the cover as PNG/JPEG.
- Output sizes: 1200×1800, 1600×2400, 1072×1448, 1264×1680 and 750×1100.

## Support

Questions, bug reports and suggestions: [MobileRead thread](https://www.mobileread.com/forums/showthread.php?t=376555).

## Requirements

calibre 6.0 or later (Windows, macOS, Linux).
