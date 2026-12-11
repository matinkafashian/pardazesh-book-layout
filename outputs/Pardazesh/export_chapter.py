import argparse
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZIP_DEFLATED

from lxml import etree as ET
from arrange import arrange, QUESTION, W, text

HERE = Path(__file__).resolve().parent

def word(source, docx, pdf):
    subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
                    str(HERE/"render.ps1"), str(source), str(docx or ""), str(pdf)],
                   check=True, creationflags=subprocess.CREATE_NO_WINDOW)

def prepare(arranged, dest, count, verified_starts=None, header_title=None):
    with ZipFile(arranged) as z:
        parts = {n:z.read(n) for n in z.namelist()}
    root = ET.fromstring(parts["word/document.xml"])
    body = root.find(W+"body")
    ps = body.findall(W+"p")
    stop = next(i for i,p in enumerate(ps) if text(p)=="پاسخنامه")
    qs = [i for i,p in enumerate(ps[:stop]) if QUESTION.match(text(p).strip()) and "؟" in text(p)]
    if verified_starts is not None:
        qs = list(verified_starts)
    if len(qs)!=count:
        raise ValueError("تعداد سؤال‌ها پس از چیدن تغییر کرده است.")
    rels = ET.fromstring(parts["word/_rels/document.xml.rels"])
    targets = {r.get("Id"):r.get("Target") for r in rels}
    refs = body.find(W+"sectPr").findall(W+"headerReference")
    mapping = {e.get(W+"type"):targets[e.get("{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id")] for e in refs}
    if mapping != {"even":"header1.xml","default":"header2.xml","first":"header3.xml"}:
        raise ValueError("ساختار سربرگ این فصل نیاز به بررسی دارد.")
    title = next((text(p).strip() for p in reversed(ps[:qs[0]]) if text(p).strip()),None)
    if not title:
        raise ValueError("عنوان فصل پیدا نشد.")
    for start,end in zip(qs,qs[1:]+[stop]):
        for i in range(start,end):
            pr=ps[i].find(W+"pPr")
            if pr is None:
                pr=ET.Element(W+"pPr")
                ps[i].insert(0,pr)
            for tag,enabled in (("keepLines",True),("keepNext",i<end-1)):
                el=pr.find(W+tag)
                if el is None:
                    el=ET.Element(W+tag)
                    pr.insert(0,el)
                el.set(W+"val",str(int(enabled)))
    with ZipFile(HERE/"headers.zip") as template:
        for name in template.namelist():
            parts[name]=template.read(name)
    h=ET.fromstring(parts["word/header2.xml"])
    for t in h.iter(W+"t"):
        if t.text=="مدیریت رویدادها، اماکن و بازاریابی ورزشی":
            t.text=header_title or title
    parts["word/header2.xml"]=ET.tostring(h,encoding="utf-8")
    parts["word/document.xml"]=ET.tostring(root,encoding="utf-8")
    with ZipFile(dest,"x",ZIP_DEFLATED) as z:
        for name,data in parts.items():
            z.writestr(name,data)

def export(source, destination):
    destination=Path(destination).resolve()
    source=Path(source).resolve()
    with TemporaryDirectory(dir=destination) as tmp:
        tmp=Path(tmp)
        if source.suffix.lower()==".doc":
            word(source,tmp/"input.docx",tmp/"baseline.pdf")
            source=tmp/"input.docx"
        arranged=tmp/"arranged.docx"
        count,_=arrange(source,arranged)
        prepare(arranged,tmp/"chapter.docx",count)
        word(tmp/"chapter.docx",None,tmp/"chapter.pdf")
        for ext in ("docx","pdf"):
            if (destination/f"chapter.{ext}").exists():
                raise FileExistsError("این پوشه از قبل خروجی دارد.")
        for ext in ("docx","pdf"):
            (tmp/f"chapter.{ext}").rename(destination/f"chapter.{ext}")

if __name__=="__main__":
    import sys
    try:
        export(*sys.argv[1:])
    except Exception as error:
        print(str(error), file=sys.stderr)
        sys.exit(1)
