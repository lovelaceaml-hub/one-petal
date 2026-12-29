"""Read back every page, destination, face and illustration of a private study PDF."""
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
from urllib.parse import urlparse
import json
import fitz
from PIL import Image, ImageDraw


def readback(pdf,output,pages):
    doc=fitz.open(pdf)
    assert doc.page_count==pages and len(doc.get_toc())==pages
    assert [r[2] for r in doc.get_toc()]==list(range(1,pages+1))
    output.mkdir(exist_ok=False)
    links,fonts,frames=Counter(),{},set()
    sheet=Image.new('RGB',(4*300,3*231),'#babebc')
    draw=ImageDraw.Draw(sheet)
    for i,page in enumerate(doc):
        bounds=page.rect
        assert (bounds.width,bounds.height)==(994,710)
        assert not list(page.widgets())
        for record in page.get_links():
            assert bounds.contains(record['from'])
            if 'uri' in record:
                adr=urlparse(record['uri'])
                assert adr.scheme=='https' and adr.hostname
                links['external']+=1
            else:
                target=record.get('page',-1)
                if record['kind']==fitz.LINK_GOTO:
                    target+=1
                assert 1<=int(target)<=pages,(i+1,record)
                links['internal']+=1
        for xref,_,_,face,*_ in page.get_fonts():
            if xref not in fonts and face!='Helvetica':
                data=doc.extract_font(xref)
                assert data[-1],(face,'missing font')
                fonts[xref]=face
        for image in page.get_images():
            frames.add(image[0])
        text=page.get_text()
        assert '\ufffd' not in text and len(text)>70
        if pages==36 and i>0:
            assert f'{i+1:02d}   /   36' in text,(i+1,text[:80])
        for obj in page.get_text('blocks'):
            if obj[6]!=0:
                continue
            rect=fitz.Rect(obj[:4])
            assert bounds.contains(rect) and rect.y1<705,(i+1,obj)
        raster=page.get_pixmap(matrix=fitz.Matrix(1,1),alpha=False)
        im=Image.frombytes('RGB',(raster.width,raster.height),raster.samples)
        im.save(output/f'{i+1:02d}.jpg',quality=93)
        im.thumbnail((294,210),Image.Resampling.LANCZOS)
        x,y=300*(i%4)+3,231*((i%12)//4)+3
        sheet.paste(im,(x,y))
        draw.text((x+145,y+212),str(i+1),fill='#173540')
        if i%12==11 or i+1==pages:
            sheet.save(output/f'overview{i//12+1}.jpg',quality=93)
            sheet.paste('#babebc',(0,0,sheet.width,sheet.height))
    result=dict(pages=pages,links=dict(links),fonts=list(fonts.values()),images=len(frames))
    if pages==36:
        assert len(frames)>=75 and links['external']>=300 and links['internal']>=200
    if pages==1:
        assert len(frames)==5 and links==Counter(external=24)
    (output/'proof.json').write_text(json.dumps(result,indent=2)+'\n')
    print(pages,dict(links),len(frames))


if __name__=='__main__':
    ap=ArgumentParser(description=__doc__)
    ap.add_argument('pdf',type=Path)
    ap.add_argument('output',type=Path)
    ap.add_argument('--pages',type=int,choices=(1,5,36),default=36)
    readback(**vars(ap.parse_args()))
