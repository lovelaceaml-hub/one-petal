"""Time optional captions from the approved script and the actual mix report."""
from pathlib import Path
import argparse, json

def stamp(ms):
    s,frac=divmod(ms,1000)
    m,s=divmod(s,60)
    h,m=divmod(m,60)
    return '%02d:%02d:%02d,%03d'%(h,m,s,frac)


def cues(report):
    script=Path(__file__).resolve().parents[1]/'music'/'VOICEOVER.md'
    lines=[x.split('|')[3].strip() for x in script.read_text().splitlines()
           if x.startswith('| ') and x[2].isdigit()]
    parts=[]
    for n,line in enumerate(lines,1):
        for j,s in enumerate(line.split(' and ') if n in (5,6) else [line]):
            parts.append((n,('and ' if j else '')+s))
    if len(lines)!=14 or len(parts)!=16:raise ValueError('Check script revision')
    anchors=json.loads(report.read_text())['anchors']
    if [a['line'] for a in anchors]!=[n for n,_ in parts]:raise ValueError('Check voice timing')
    last=0
    for i,((line,text),a) in enumerate(zip(parts,anchors)):
        start=round(a['start']*1000)
        stop=round(anchors[i+1]['start']*1000)-100 if i+1<len(anchors) else 119700
        end=min(stop,max(round(a['end']*1000)+315, start+1350, start+round(1000*len(text)/17)))
        if not last<start<end<=120000 or end<round(a['end']*1000):raise ValueError('Overlapping lines')
        last=end
        yield '%d\n%s --> %s\n%s\n'%(i+1,stamp(start),stamp(end),text)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('report',type=Path)
    p.add_argument('dest',type=Path)
    args=p.parse_args()
    args.dest.write_text('\n'.join(cues(args.report)),encoding='utf-8')
