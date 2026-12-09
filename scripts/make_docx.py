#!/usr/bin/env python
"""Convierte un documento Markdown de docs/ a Word (.docx) editable con pandoc,
con el formato de los informes del grupo: portada, logo de la Universidad del Valle en el encabezado
de cada página, Times New Roman 12, títulos en negro y tablas rojas y blancas.
La portada se arma con los campos portada_titulo y portada_entrega del encabezado YAML del Markdown.

    python scripts/make_docx.py 01_modelo_relacional_oltp     -> docs/word/01_modelo_relacional_oltp.docx

Atención: volver a ejecutarlo sobrescribe el .docx. Si ya lo editaste en Word, guarda tus cambios con otro nombre.
"""
from __future__ import annotations

import re
import shutil
import struct
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
OUT = DOCS / "word"
TEMPLATE = DOCS / "_plantilla_word.docx"
TEXT_W, TEXT_H = 6.4, 7.8          # área útil para figuras en pulgadas (carta, márgenes de 1" y encabezado)
LOGO = DOCS / "img" / "logo_univalle.png"
LOGO_W_IN = 4.6                    # ancho del logo en el encabezado, igual que en el informe 1
FONT_NAME = "Times New Roman"
PORTADA = {                        # datos de la portada, tal como aparecen en el informe 1
    "integrantes": ["Juan Fernando Duque Jojoa - 2610342", "Juan Pablo Charry Ramírez - 2040579",
                    "Kevin Trujillo Riascos - 1830771", "Venus Juliana Paipilla 2343803"],
    "curso": "Curso: Introducción a la ciencia de datos",
    "profesor": "Oswaldo Solarte Pabon",
    "institucion": ["Universidad Del Valle", "Facultad De Ingeniería", "Santiago de Cali", "2026"],
}
RED = "C8102E"                     # rojo de las tablas (similar al del logo de la Universidad del Valle)
BLACK = "000000"


def build_template() -> None:
    """Toma la plantilla por defecto de pandoc y ajusta fuentes, tablas, idioma y página."""
    tmp = Path(tempfile.mkdtemp())
    raw = tmp / "ref.docx"
    raw.write_bytes(subprocess.run(["pandoc", "--print-default-data-file", "reference.docx"], capture_output=True, check=True).stdout)
    with zipfile.ZipFile(raw) as z:
        files = {n: z.read(n) for n in z.namelist()}
    st = files["word/styles.xml"].decode("utf-8")
    font = f'<w:rFonts w:ascii="{FONT_NAME}" w:hAnsi="{FONT_NAME}" w:eastAsia="{FONT_NAME}" w:cs="{FONT_NAME}" />'
    st = re.sub(r'<w:rPrDefault>\s*<w:rPr>.*?</w:rPr>\s*</w:rPrDefault>',
                f'<w:rPrDefault><w:rPr>{font}<w:sz w:val="24" /><w:szCs w:val="24" /><w:lang w:val="es-CO" w:eastAsia="es-CO" w:bidi="ar-SA" /></w:rPr></w:rPrDefault>', st, flags=re.S)
    st = re.sub(r'<w:pPrDefault>.*?</w:pPrDefault>',
                '<w:pPrDefault><w:pPr><w:spacing w:after="120" w:line="276" w:lineRule="auto" /></w:pPr></w:pPrDefault>', st, flags=re.S)
    # cuerpo de texto
    st = re.sub(r'(<w:style w:type="paragraph" w:styleId="BodyText">.*?<w:spacing )w:before="180" w:after="180"', r'\1w:before="100" w:after="120"', st, flags=re.S)
    # títulos: Times New Roman 12 en negrita y negro, como en el informe 1
    for sid, size in (("Title", 24), ("Subtitle", 24), ("Heading1", 24), ("Heading2", 24), ("Heading3", 24)):
        m = re.search(rf'<w:style w:type="paragraph" w:styleId="{sid}">.*?</w:style>', st, re.S)
        block = m.group(0)
        new_rpr = f'<w:rPr>{font}<w:b /><w:color w:val="{BLACK}" /><w:sz w:val="{size}" /><w:szCs w:val="{size}" /></w:rPr>'
        if sid == "Subtitle":
            new_rpr = f'<w:rPr>{font}<w:color w:val="{BLACK}" /><w:sz w:val="{size}" /><w:szCs w:val="{size}" /></w:rPr>'
        block2 = re.sub(r'<w:rPr>.*?</w:rPr>', new_rpr, block, flags=re.S)
        if sid.startswith("Heading"):
            block2 = re.sub(r'<w:spacing [^/]*/>', '<w:spacing w:before="240" w:after="80" />', block2)
        st = st.replace(block, block2)
    # todos los estilos de título (y sus estilos de carácter vinculados) en negro
    def blacken(m: re.Match) -> str:
        return re.sub(r'<w:color [^>]*/>', f'<w:color w:val="{BLACK}" />', m.group(0))
    st = re.sub(r'<w:style [^>]*w:styleId="(?:Title|Subtitle|Heading\d)(?:Char)?".*?</w:style>|<w:style [^>]*w:styleId="TOCHeading".*?</w:style>',
                blacken, st, flags=re.S)
    # tablas: bordes finos rojos, encabezado rojo con texto blanco en negrita, texto de 11 pt
    m = re.search(r'<w:style w:type="table" w:default="1" w:styleId="Table">.*?</w:style>', st, re.S)
    border = f'w:val="single" w:sz="4" w:space="0" w:color="{RED}"'
    table_style = f'''<w:style w:type="table" w:default="1" w:styleId="Table">
    <w:name w:val="Table" /><w:basedOn w:val="TableNormal" /><w:qFormat />
    <w:pPr><w:spacing w:before="0" w:after="0" w:line="240" w:lineRule="auto" /></w:pPr>
    <w:rPr><w:sz w:val="22" /><w:szCs w:val="22" /></w:rPr>
    <w:tblPr>
      <w:tblInd w:w="0" w:type="dxa" />
      <w:tblBorders><w:top {border}/><w:left {border}/><w:bottom {border}/><w:right {border}/><w:insideH {border}/><w:insideV {border}/></w:tblBorders>
      <w:tblCellMar><w:top w:w="45" w:type="dxa" /><w:left w:w="90" w:type="dxa" /><w:bottom w:w="45" w:type="dxa" /><w:right w:w="90" w:type="dxa" /></w:tblCellMar>
    </w:tblPr>
    <w:tblStylePr w:type="firstRow">
      <w:rPr><w:b /><w:color w:val="FFFFFF" /></w:rPr>
      <w:tcPr><w:shd w:val="clear" w:color="auto" w:fill="{RED}" /></w:tcPr>
    </w:tblStylePr>
  </w:style>'''
    st = st.replace(m.group(0), table_style)
    # código (bloques y texto en línea): letra de 9 pt para que las líneas quepan sin partirse
    def small_code(m: re.Match) -> str:
        block = m.group(0)
        block = re.sub(r'<w:sz w:val="\d+"\s*/>', '', block)
        return block.replace("</w:rPr>", '<w:sz w:val="18" /><w:szCs w:val="18" /></w:rPr>', 1) if "<w:rPr>" in block \
            else block.replace("</w:style>", '<w:rPr><w:sz w:val="18" /><w:szCs w:val="18" /></w:rPr></w:style>')
    st = re.sub(r'<w:style w:type="character" w:customStyle="1" w:styleId="VerbatimChar">.*?</w:style>', small_code, st, flags=re.S)
    # párrafos dentro de tablas (estilo Compact) sin espacio extra
    st = re.sub(r'(<w:style w:type="paragraph" w:customStyle="1" w:styleId="Compact">.*?<w:spacing )w:before="36" w:after="36"', r'\1w:before="0" w:after="0"', st, flags=re.S)
    files["word/styles.xml"] = st.encode("utf-8")
    # página carta: márgenes de 1" y 1,5" arriba para el logo del encabezado
    doc = files["word/document.xml"].decode("utf-8")
    doc = re.sub(r'<w:sectPr>.*?</w:sectPr>', '<w:sectPr><w:pgSz w:w="12240" w:h="15840" /><w:pgMar w:top="2160" w:right="1440" w:bottom="1440" w:left="1440" w:header="720" w:footer="708" w:gutter="0" /></w:sectPr>', doc, flags=re.S)
    files["word/document.xml"] = doc.encode("utf-8")
    with zipfile.ZipFile(TEMPLATE, "w", zipfile.ZIP_DEFLATED) as z:
        for n, data in files.items():
            z.writestr(n, data)
    shutil.rmtree(tmp, ignore_errors=True)


def xml_text(t: str) -> str:
    return t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def cover_xml(titulo: str, entrega: str, title: str) -> str:
    """Portada como la del informe 1 (texto centrado), salto de página y título del documento."""
    def p(text: str, bold: bool = False, before: int = 0) -> str:
        rpr = "<w:rPr><w:b /></w:rPr>" if bold else ""
        return (f'<w:p><w:pPr><w:spacing w:before="{before}" w:after="0" w:line="360" w:lineRule="auto" /><w:jc w:val="center" /></w:pPr>'
                f'<w:r>{rpr}<w:t xml:space="preserve">{xml_text(text)}</w:t></w:r></w:p>')
    parts = [p(titulo, True, 1300), p(entrega, True), p("Integrantes", True, 1500)]
    parts += [p(n) for n in PORTADA["integrantes"]]
    parts += [p(PORTADA["curso"], True, 1100), p("Profesor", True, 900), p(PORTADA["profesor"])]
    inst = PORTADA["institucion"]
    parts += [p(inst[0], True, 1200)] + [p(x) for x in inst[1:]]
    parts.append('<w:p><w:r><w:br w:type="page" /></w:r></w:p>')
    parts.append(f'<w:p><w:pPr><w:pStyle w:val="Title" /></w:pPr><w:r><w:t xml:space="preserve">{xml_text(title)}</w:t></w:r></w:p>')
    return "\n".join(parts)


def apply_cover(text: str) -> str:
    """Si el YAML trae portada_titulo, reemplaza el título de pandoc por portada + título."""
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    if not m:
        return text
    yaml = m.group(1)
    field = lambda k: (re.search(rf'^{k}:\s*"?(.*?)"?\s*$', yaml, re.M) or [None, None])[1]
    titulo, entrega, title = field("portada_titulo"), field("portada_entrega"), field("title")
    if not titulo:
        return text
    yaml = re.sub(r'^title:.*\n?', "", yaml, flags=re.M)
    block = "```{=openxml}\n" + cover_xml(titulo, entrega or "", title or "") + "\n```\n"
    return f"---\n{yaml}\n---\n\n{block}" + text[m.end():]


def png_size(path: Path) -> tuple[int, int]:
    with open(path, "rb") as f:
        head = f.read(24)
    return struct.unpack(">II", head[16:24])


def prepare_markdown(src: Path) -> str:
    text = src.read_text(encoding="utf-8")
    # anchos de columna proporcionales (mismo ajuste que el PDF)
    tmp_in, tmp_out = Path(tempfile.mktemp(suffix=".md")), Path(tempfile.mktemp(suffix=".md"))
    tmp_in.write_text(text, encoding="utf-8")
    subprocess.run([sys.executable, str(ROOT / "scripts" / "fit_tables.py"), str(tmp_in), str(tmp_out)], check=True)
    text = tmp_out.read_text(encoding="utf-8")

    # imágenes: ancho que quepa en la página sin pasarse de alto
    def size_image(m: re.Match) -> str:
        alt, path, attrs = m.group(1), m.group(2), m.group(3) or ""
        img = (src.parent / path).resolve()
        if not img.exists() or img.suffix.lower() != ".png":
            return m.group(0)
        w, h = png_size(img)
        width = min(TEXT_W, TEXT_H * w / h)
        pct = re.search(r"width=(\d+)%", attrs)
        if pct:
            width = min(width, TEXT_W * int(pct.group(1)) / 100)
        return f"![{alt}]({path}){{width={width:.2f}in}}"
    text = re.sub(r"!\[([^\]]*)\]\(([^)]+)\)(\{[^}]*\})?", size_image, text)
    return apply_cover(text)


def style_tables(docx: Path) -> None:
    """Aplica directamente bordes rojos y encabezado rojo con texto blanco en negrita a cada tabla."""
    with zipfile.ZipFile(docx) as z:
        files = {n: z.read(n) for n in z.namelist()}
    doc = files["word/document.xml"].decode("utf-8")
    border = f'w:val="single" w:sz="4" w:space="0" w:color="{RED}"'
    borders = (f'<w:tblBorders><w:top {border}/><w:left {border}/><w:bottom {border}/><w:right {border}/>'
               f'<w:insideH {border}/><w:insideV {border}/></w:tblBorders>')

    def header_row(row: str) -> str:
        row = row.replace("<w:tcPr />", f'<w:tcPr><w:shd w:val="clear" w:color="auto" w:fill="{RED}" /></w:tcPr>')
        row = re.sub(r"<w:r><w:rPr>(<w:rStyle [^>]*/>)?", lambda m: "<w:r><w:rPr>" + (m.group(1) or "") + f'<w:b /><w:color w:val="FFFFFF" />', row)
        row = re.sub(r"<w:r>(?=<w:t)", f'<w:r><w:rPr><w:b /><w:color w:val="FFFFFF" /></w:rPr>', row)
        return row

    def table(m: re.Match) -> str:
        t = m.group(0)
        t = re.sub(r"(<w:tblW [^>]*/>)", lambda w: w.group(1) + borders, t, count=1)   # el orden del esquema exige tblBorders tras tblW
        return re.sub(r"<w:tr><w:trPr><w:tblHeader[^>]*/></w:trPr>.*?</w:tr>", lambda r: header_row(r.group(0)), t, count=1, flags=re.S)

    doc = re.sub(r"<w:tbl>.*?</w:tbl>", table, doc, flags=re.S)
    # sin marcadores (bookmarks): Google Docs los muestra como iconos junto a cada título
    doc = re.sub(r"<w:bookmarkStart [^>]*/>|<w:bookmarkEnd [^>]*/>", "", doc)
    # que ninguna fila de tabla quede partida entre dos páginas
    doc = doc.replace("<w:tr><w:trPr><w:tblHeader", "<w:tr><w:trPr><w:cantSplit /><w:tblHeader")
    doc = re.sub(r"<w:tr>(?=<w:tc>)", "<w:tr><w:trPr><w:cantSplit /></w:trPr>", doc)
    files["word/document.xml"] = doc.encode("utf-8")
    ct = files["[Content_Types].xml"].decode("utf-8")
    if 'Extension="png"' not in ct:                        # declaración general de imágenes PNG
        ct = ct.replace('<Default Extension="xml"', '<Default Extension="png" ContentType="image/png" /><Default Extension="xml"', 1)
        files["[Content_Types].xml"] = ct.encode("utf-8")
    if LOGO.exists():
        add_logo_header(files)
    with zipfile.ZipFile(docx, "w", zipfile.ZIP_DEFLATED) as z:
        for n, data in files.items():
            z.writestr(n, data)


def add_logo_header(files: dict) -> None:
    """Agrega el logo de la universidad como encabezado de todas las páginas."""
    from struct import unpack
    w_px, h_px = unpack(">II", LOGO.read_bytes()[16:24])
    cx = int(LOGO_W_IN * 914400); cy = int(cx * h_px / w_px)
    ns = ('xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
          'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
          'xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing" '
          'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
          'xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture"')
    files["word/header1.xml"] = (
        f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:hdr {ns}><w:p><w:pPr><w:jc w:val="center" /></w:pPr><w:r><w:drawing>'
        f'<wp:inline distT="0" distB="0" distL="0" distR="0"><wp:extent cx="{cx}" cy="{cy}" /><wp:docPr id="9001" name="Logo Universidad del Valle" />'
        '<wp:cNvGraphicFramePr><a:graphicFrameLocks noChangeAspect="1" /></wp:cNvGraphicFramePr>'
        '<a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture"><pic:pic>'
        '<pic:nvPicPr><pic:cNvPr id="9001" name="logo_univalle.png" /><pic:cNvPicPr /></pic:nvPicPr>'
        '<pic:blipFill><a:blip r:embed="rIdLogo" /><a:stretch><a:fillRect /></a:stretch></pic:blipFill>'
        f'<pic:spPr><a:xfrm><a:off x="0" y="0" /><a:ext cx="{cx}" cy="{cy}" /></a:xfrm><a:prstGeom prst="rect"><a:avLst /></a:prstGeom></pic:spPr>'
        '</pic:pic></a:graphicData></a:graphic></wp:inline></w:drawing></w:r></w:p></w:hdr>').encode("utf-8")
    files["word/_rels/header1.xml.rels"] = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rIdLogo" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="media/logo_univalle.png" />'
        '</Relationships>').encode("utf-8")
    files["word/media/logo_univalle.png"] = LOGO.read_bytes()
    ct = files["[Content_Types].xml"].decode("utf-8")
    if "/word/header1.xml" not in ct:
        ct = ct.replace("</Types>", '<Override PartName="/word/header1.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.header+xml" /></Types>')
    files["[Content_Types].xml"] = ct.encode("utf-8")
    rels = files["word/_rels/document.xml.rels"].decode("utf-8")
    if 'Id="rIdHdrLogo"' not in rels:
        rels = rels.replace("</Relationships>", '<Relationship Id="rIdHdrLogo" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/header" Target="header1.xml" /></Relationships>')
    files["word/_rels/document.xml.rels"] = rels.encode("utf-8")
    doc = files["word/document.xml"].decode("utf-8")
    if 'xmlns:r=' not in doc[:2000]:
        doc = doc.replace("<w:document ", '<w:document xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" ', 1)
    if "rIdHdrLogo" not in doc:
        doc = re.sub(r"(<w:sectPr[^>]*>)", r'\1<w:headerReference w:type="default" r:id="rIdHdrLogo" />', doc)
    files["word/document.xml"] = doc.encode("utf-8")


def main():
    name = sys.argv[1] if len(sys.argv) > 1 else "01_modelo_relacional_oltp"
    src = DOCS / f"{name}.md"
    build_template()
    OUT.mkdir(exist_ok=True)
    md = Path(tempfile.mktemp(suffix=".md"))
    md.write_text(prepare_markdown(src), encoding="utf-8")
    out = OUT / f"{name}.docx"
    subprocess.run(["pandoc", str(md), "-o", str(out), "--reference-doc", str(TEMPLATE),
                    f"--resource-path={DOCS}", "-f", "markdown-implicit_figures+implicit_figures"], check=True)
    style_tables(out)
    print(f"{out.relative_to(ROOT)} ({out.stat().st_size / 1024:,.0f} KB)")


if __name__ == "__main__":
    main()
