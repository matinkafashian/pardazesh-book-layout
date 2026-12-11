import re,sys
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
from copy import deepcopy
from lxml import etree as E
sys.path.insert(0,'outputs/Pardazesh')
from arrange import W
from export_chapter import prepare
p=Path('work/political'); out=Path('outputs/political');out.mkdir(exist_ok=True)
with ZipFile(p/'current.docx') as z: parts={n:z.read(n) for n in z.namelist()}
r=E.fromstring(parts['word/document.xml']); b=r.find(W+'body');els=list(b)
def txt(x):return ''.join(t.text or '' for t in x.iter(W+'t')).strip()
a=list(map(txt,els)); pat=re.compile(r'^(?:###\s*)?(?:صورت سؤال\s*\(|سؤال\s*)?(\d+)\s*[:)\-]')
starts=[i for i,t in enumerate(a) if (t.startswith(('صورت سؤال','سؤال ','###')) and pat.match(t))]
nums=[int(pat.match(a[i])[1]) for i in starts];assert nums==[1,2,3,3,*range(5,19),*range(18,31)],nums
rules={'تبیین مختصات مفهومی سؤال':'موضوع سوال','کالبدشکافی هسته علمی (تشریح جامع گزینه صحیح)':'پاسخ تشریحی','آسیب‌شناسی گزینه‌های انحرافی':'بررسی گزینه‌های دیگر','افق‌های تکمیلی، جداول تطبیقی و مهارت‌های آزمون':'جدول مقایسه‌ای'}
digits=str.maketrans('0123456789','۰۱۲۳۴۵۶۷۸۹')
def para(t,bold=False,keep=False):
 x=E.Element(W+'p');pr=E.SubElement(x,W+'pPr')
 if keep:E.SubElement(pr,W+'keepNext')
 E.SubElement(pr,W+'jc',{W+'val':'lowKashida'})
 rr=E.SubElement(x,W+'r');fmt=E.SubElement(rr,W+'rPr');E.SubElement(fmt,W+'rFonts',{W+'cs':'B Nazanin'})
 if bold:
  for tag in ['b','bCs']:E.SubElement(fmt,W+tag)
 for tag in ['sz','szCs']:E.SubElement(fmt,W+tag,{W+'val':'22'})
 E.SubElement(fmt,W+'rtl');E.SubElement(rr,W+'t').text=t
 return x
questions=[];answers=[];idx=[];expected=[]
for j,(i,end) in enumerate(zip(starts,starts[1:]+[len(a)-1])):
 if j==18:continue
 n=4 if j==3 else nums[j];pn=str(n).translate(digits)
 k=next(h for h in range(i,end) if a[h].startswith('کلید نهایی'));ref=next(h for h in range(k,end) if a[h]=='شناسنامه علمی و مآخذ')
 q=' '.join(a[i:k]);q=pat.sub('',q,count=1).strip();q=re.sub(r'^\s*\)', '',q).strip()
 opt=re.split(r'(?<!\S)([۱-۴1-4])\)\s*',q)
 assert len(opt)==9 and [int(v) for v in opt[1::2]]==[1,2,3,4],(n,q)
 idx.append(5+len(questions));questions.append(para(pn+'. '+opt[0].strip(),True))
 for u,v in zip(opt[1::2],opt[2::2]):questions.append(para(u+') '+v.strip()))
 key=' '.join(a[k:next(h for h in range(k,ref) if a[h] in rules)]).split('گزینه صحیح',1)[1].strip()
 answers.append(para('پاسخ '+pn+' ـ گزینه صحیح'+key,True,True))
 body=els[next(h for h in range(k,ref) if a[h] in rules):ref]
 assert [txt(x) for x in body if txt(x) in rules]==list(rules)
 rows=[para(rules[txt(x)],True,True) if txt(x) in rules else deepcopy(x) for x in body];answers.extend(rows)
 expected.append([txt(answers[-len(rows)-1])]+[rules.get(txt(x),txt(x)) for x in body])
h=para('پاسخنامه',True,True);E.SubElement(h[0],W+'pageBreakBefore')
b[:]=els[:5]+questions+[h]+answers+[els[-1]]
parts['word/document.xml']=E.tostring(r,encoding='utf-8')
with ZipFile(p/'arranged.docx','w',ZIP_DEFLATED) as z:
 for name,data in parts.items():z.writestr(name,data)
dest=out/'political-1405.docx'
prepare(p/'arranged.docx',dest,30,idx,'دکترای علوم سیاسی ۱۴۰۵')
with ZipFile(dest) as z:final=list(E.fromstring(z.read('word/document.xml')).find(W+'body'))
ix=next(i for i,x in enumerate(final) if txt(x)=='پاسخنامه')
assert [txt(x) for x in final[ix+1:-1]]==sum(expected,[])
assert [int(txt(final[j]).split('.')[0]) for j in idx]==list(range(1,31))
print('verified 30 question numbers and 30 complete answer blocks')
