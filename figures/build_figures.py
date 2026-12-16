"""Assemble the vector panels using the same layout and DPI as the Word manuscript."""
import json
from pathlib import Path
from pypdf import PdfReader,PdfWriter,Transformation
import pypdfium2 as pdfium

def main():
    root=Path(__file__).resolve().parent
    config=json.loads((root/'layout.json').read_text('utf-8'))
    src=root.parent/'work'/'figures'
    out=root.parent/'work'/'combined'
    out.mkdir(exist_ok=True)
    for g in config:
        name=f"Figure{g['number']}"
        writer=PdfWriter()
        page=writer.add_blank_page(width=g['width'],height=g['height'])
        for filename,dx,dy in g['panels']:
            panel=PdfReader(src/filename).pages[0]
            page.merge_transformed_page(panel,Transformation().translate(dx,dy))
        path=out/f'{name}.pdf'
        with path.open('wb') as file:
            writer.write(file)
        dpi=g['dpi']
        doc=pdfium.PdfDocument(path)
        pg=doc[0]
        bm=pg.render(scale=dpi/72)
        bm.to_pil().convert('RGB').save(out/f'{name}.png',dpi=(dpi,dpi))
        bm.close()
        pg.close()
        doc.close()
        print(name, 'Word width', g['word_width_pt'], 'pt')

if __name__=='__main__':
    main()

