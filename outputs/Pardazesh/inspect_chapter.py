import re
from collections import Counter
from zipfile import ZipFile
from xml.etree import ElementTree as ET

W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
def inspect_chapter(path):
    with ZipFile(path) as archive:
        body = ET.fromstring(archive.read('word/document.xml')).find(W+'body')
        styles = ET.fromstring(archive.read('word/styles.xml'))
        names = {s.get(W+'styleId'): s.find(W+'name').get(W+'val') for s in styles.findall(W+'style') if s.find(W+'name') is not None}
    roles = Counter()
    nums = []
    issues = []
    for pos,p in enumerate(body.findall(W+'p'),1):
        text = ''.join(t.text or '' for t in p.iter(W+'t')).strip()
        style = p.find('./'+W+'pPr/'+W+'pStyle')
        if style is not None:
            roles[names.get(style.get(W+'val'),'')] += 1
        match = re.match(r'^\s*[-ـ]?\s*(\d{2,3})\s*[-ـ.،)]',text)
        if match and '؟' in text:
            nums.append(int(match[1]))
    for number,count in Counter(nums).items():
        if count>1: issues.append(f'شمارهٔ {number} در {count} صورت سؤال احتمالی دیده شد.')
    return roles,nums,issues
