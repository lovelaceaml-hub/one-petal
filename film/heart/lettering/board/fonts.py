"""Use one family for all lettering, annotations and cue diagrams."""

from io import BytesIO
from pathlib import Path
from fontTools.ttLib import TTFont as Font
from fontTools.varLib.instancer import instantiateVariableFont
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont


def install(base):
    base = Path(base)
    for alias, stem, w in (
        ('J', 'PlusJakartaSans', 500),
        ('B', 'PlusJakartaSans', 750),
    ):
        f = next(base.glob(stem + '*.ttf'))
        static = instantiateVariableFont(Font(f), {'wght': w}, optimize=True)
        for name in static['name'].names:
            if name.nameID == 6:
                name.string = (stem + '-' + str(w)).encode(name.getEncoding())
        table = BytesIO()
        static.save(table)
        table.seek(0)
        pdfmetrics.registerFont(TTFont(alias, table))
