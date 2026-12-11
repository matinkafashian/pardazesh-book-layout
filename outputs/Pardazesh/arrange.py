"""Arrange a single chapter only when every question matches the verified input pattern."""
import re
from copy import deepcopy
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile
from lxml import etree as ET

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
QUESTION = re.compile(r"^\s*(\d+)\s*[-ـ.]")
KEY = "اعلام گزینه صحیح و اعتبارسنجی علمی"

def text(p):
    return "".join(p.itertext()) if p.tag != W+"p" else "".join(n.text or "" for n in p.iter(W+"t"))

def label(value):
    p = ET.Element(W+"p")
    prop = ET.SubElement(p,W+"pPr")
    ET.SubElement(prop,W+"bidi")
    ET.SubElement(prop,W+"keepNext")
    run = ET.SubElement(p,W+"r")
    fmt = ET.SubElement(run,W+"rPr")
    ET.SubElement(fmt,W+"rFonts",{W+"cs":"B Nazanin"})
    ET.SubElement(fmt,W+"bCs")
    ET.SubElement(fmt,W+"szCs",{W+"val":"22"})
    ET.SubElement(fmt,W+"rtl")
    ET.SubElement(run,W+"t").text = value
    return p

def arrange(source, target):
    if Path(target).exists():
        raise FileExistsError(target)
    with ZipFile(source) as src:
        root = ET.fromstring(src.read("word/document.xml"))
        body = root.find(W+"body")
        items = list(body)
        if items[-1].tag != W+"sectPr" or any(p.tag != W+"p" or p.find(".//"+W+"sectPr") is not None for p in items[:-1]):
            raise ValueError("ساختار بخش‌ها نیاز به بازبینی دارد")
        ps = items[:-1]
        texts = [text(p).strip() for p in ps]
        starts = [i for i,t in enumerate(texts) if QUESTION.match(t) and "؟" in t]
        if not starts or starts[0]>3:
            raise ValueError("مرز اولین سؤال نامطمئن است")
        option_start = re.compile(r"^\s*([۱-۴1-4])[.)ـ-]")
        option_number = re.compile(r"(?:^|\s)([۱-۴1-4])[.)ـ-]")
        used_options = set()
        questions, answers, original_order = [], [], []
        for i,end in zip(starts,starts[1:]+[len(ps)]):
            k = i+1
            while k < end and option_start.match(texts[k]):
                used_options.add(k)
                k += 1
            nums = [int(n) for n in option_number.findall(" ".join(texts[i+1:k]))]
            if nums != [1,2,3,4] or k == end:
                raise ValueError(f"گزینه‌ها یا پاسخ مشخص نیست؛ بند {i+1}: {texts[i][:90]}")
            # A parenthetical note before the explicit answer heading belongs to the prompt.
            while k < end and texts[k].startswith("(نکته:"):
                k += 1
            if k == end:
                raise ValueError(f"عنوان پاسخ پیدا نشد؛ بند {i+1}: {texts[i][:90]}")
            if not (texts[k].startswith(KEY) or texts[k] in {"گزینهٔ صحیح", "گزینه صحیح"}):
                raise ValueError(f"عنوان آغاز پاسخ نیاز به تأیید دارد؛ بند {k+1}: {texts[k][:90]}")
            questions.extend(ps[i:k])
            title = label("پاسخ سؤال "+QUESTION.match(texts[i])[1])
            answers.extend([title,*ps[k:end]])
            original_order.extend([*ps[i:k],*ps[k:end]])
        for idx,t in enumerate(texts):
            if idx not in used_options and option_start.match(t) and idx not in starts:
                end = idx
                while end < len(texts) and option_start.match(texts[end]) and end not in starts:
                    end += 1
                markers = [int(n) for n in option_number.findall(" ".join(texts[idx:end]))]
                if markers[:4] != [1,2,3,4]:
                    continue
                raise ValueError(f"بند شماره‌دار خارج از گزینه‌های تأییدشده؛ بند {idx+1}: {t[:90]}")
        assert original_order == ps[starts[0]:]
        heading = label("پاسخنامه")
        ET.SubElement(heading[0],W+"pageBreakBefore")
        ordered = [*ps[:starts[0]],*questions,heading,*answers,items[-1]]
        body[:] = ordered
        payload = BytesIO()
        with ZipFile(payload,"w") as out:
            for info in src.infolist():
                out.writestr(deepcopy(info),ET.tostring(root, encoding="UTF-8",xml_declaration=True,standalone=True) if info.filename=="word/document.xml" else src.read(info))
        payload.seek(0)
        with ZipFile(payload) as out:
            reread = list(ET.fromstring(out.read("word/document.xml")).find(W+"body"))
            assert len(reread)==len(ordered)
            assert all(ET.tostring(x,method="c14n")==ET.tostring(y,method="c14n") for x,y in zip(ordered,reread))
            assert all(src.read(n)==out.read(n) for n in src.namelist() if n!="word/document.xml")
        with open(target,"xb") as f:
            f.write(payload.getvalue())
        return len(starts), len(ps)


