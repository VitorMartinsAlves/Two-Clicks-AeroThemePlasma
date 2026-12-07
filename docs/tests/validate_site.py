"""Validate local assets, links, metadata and static HTML archive."""
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit, unquote
import xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parents[1]
PAGES=["index.html","pt-br.html","nostalgia.html","nostalgia-pt-br.html"]

class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids=set()
        self.links=[]
        self.references=0
        self.canonical=[]
        self.alternates=[]
        self.h1=0
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if "id" in a:
            assert a["id"] not in self.ids, f"duplicate ID: {a['id']}"
            self.ids.add(a["id"])
        if tag=="h1": self.h1+=1
        if tag=="article" and "archive-item" in a.get("class","").split(): self.references+=1
        if tag=="link" and a.get("rel")=="canonical": self.canonical.append(a.get("href"))
        if tag=="link" and a.get("rel")=="alternate": self.alternates.append(a.get("hreflang"))
        for attr in ("href","src"):
            if attr in a: self.links.append(a[attr])

pages={}
for name in PAGES:
    p=Page()
    p.feed((ROOT/name).read_text(encoding="utf-8"))
    assert p.h1==1, (name,p.h1)
    assert len(p.canonical)==1 and set(p.alternates)=={"en","pt-BR","x-default"}, name
    assert p.references>=1000 if name.startswith("nostalgia") else p.references==0, name
    pages[name]=p
for name,p in pages.items():
    for link in p.links:
        u=urlsplit(link)
        if u.scheme or u.netloc: continue
        path=unquote(u.path) or name
        target=ROOT/path
        assert target.exists(), (name,link)
        if u.fragment and path in pages:
            assert unquote(u.fragment) in pages[path].ids, (name,link)
for name in ("sitemap.xml","assets/orb.svg","assets/landscape.svg","assets/win7-wallpaper.svg"): ET.parse(ROOT/name)
assert pages["nostalgia.html"].references==pages["nostalgia-pt-br.html"].references
print("Validated",len(pages),"pages and",pages["nostalgia.html"].references,"references per locale.")

import struct
icons=list((ROOT/"assets/win7-icons").glob("*.ico"))
assert len(icons)>=15
for icon in icons:
    data=icon.read_bytes()
    assert len(data)>=6, icon
    reserved, kind, count=struct.unpack_from("<HHH",data)
    assert reserved==0 and kind==1 and count>0, icon
    assert len(data)>=6+16*count, icon
    for i in range(count):
        size,offset=struct.unpack_from("<II",data,6+16*i+8)
        assert size>0 and offset>=6+16*count and offset+size<=len(data), icon
print("Validated",len(icons),"Windows icon files.")
