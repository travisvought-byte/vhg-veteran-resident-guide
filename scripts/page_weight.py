"""Smaller page files with the same content (December 19, 2026: half the guide's visitors are on phones).

compact_path: the state map's outlines with the same points, written as short relative moves. A state page carries
the whole map, so this is most of what a phone saves on the HTML itself.

slim_records: the copy of each state's records that the page script loads (assets/editions/<state>.js) keeps only
the fields some page script reads. Every record keeps all its fields in data/public/, which is what the pages link for
download and what the review tools use; nothing a visitor can see is dropped, because a field no script names cannot
be shown.
"""
import json,re

_CMD=re.compile(r'([MLZmlz])([^MLZmlz]*)')
_NUM=re.compile(r'-?\d+(?:\.\d+)?')

def _fmt(v):
    v=round(v,3)
    return str(int(v)) if v==int(v) else repr(v)

def _points(d):
    """Absolute points of each subpath, in order, for paths made of M, L and Z."""
    subpaths=[];cx=cy=sx=sy=0.0
    for cmd,body in _CMD.findall(d):
        nums=[float(n) for n in _NUM.findall(body)]
        if cmd in 'Zz':
            cx,cy=sx,sy;continue
        rel=cmd in 'ml'
        for i in range(0,len(nums),2):
            x,y=nums[i],nums[i+1]
            if rel:x,y=cx+x,cy+y
            if cmd in 'Mm' and i==0:
                subpaths.append([]);sx,sy=x,y
            subpaths[-1].append((round(x,3),round(y,3)));cx,cy=x,y
    return [[p for j,p in enumerate(sp) if j==0 or p!=sp[j-1]] for sp in subpaths]

def compact_path(d):
    """The same outline: relative coordinates, repeated points left out, checked against the original."""
    assert set(re.findall(r'[A-Za-z]',d))<= set('MLZ'),'compact_path handles M, L and Z only'
    out=[];cx=cy=sx=sy=0.0
    for cmd,body in _CMD.findall(d):
        nums=[float(n) for n in _NUM.findall(body)]
        if cmd=='Z':
            out.append('z');cx,cy=sx,sy;continue
        for i in range(0,len(nums),2):
            x,y=nums[i],nums[i+1]
            if cmd=='M' and i==0:
                out.append(('M'+_fmt(x)+','+_fmt(y)) if not out else ('m'+_fmt(x-cx)+','+_fmt(y-cy)))
                out.append('l');sx,sy=x,y;cx,cy=x,y;continue
            if (x,y)==(cx,cy):continue
            dx,dy=x-cx,y-cy
            out.append(('' if out[-1]=='l' else ' ')+_fmt(dx)+('' if dy<0 else ',')+_fmt(dy));cx,cy=x,y
    short=re.sub(r'l(?=[zm]|$)','',''.join(out))
    assert _points(short)==_points(d),'compact path draws the same points'
    return short

_FIELD=re.compile(r'^[a-z][a-z0-9_]*$')

def slim_records(value,code):
    """Drop object keys that no page script names. Only field-like keys (lower_snake_case) are ever dropped, and a
    key stays when its name appears anywhere in the scripts, even inside a string, so the test errs toward keeping."""
    named={}
    def keep(k):
        if not _FIELD.match(k):return True
        if k not in named:
            named[k]=re.search(r'(?<![A-Za-z0-9_$])'+re.escape(k)+r'(?![A-Za-z0-9_$])',code) is not None
        return named[k]
    def walk(v):
        if isinstance(v,dict):return {k:walk(x) for k,x in v.items() if keep(k)}
        if isinstance(v,list):return [walk(x) for x in v]
        return v
    return walk(value)

def compact_json(value):
    return json.dumps(value,separators=(',',':'))
