import requests
from bs4 import BeautifulSoup
from concurrent.futures import ThreadPoolExecutor
import re

LANGS = {'ar':'العربية','zh':'الصينية','ja':'اليابانية','ko':'الكورية','en':'الإنجليزية','fr':'الفرنسية','de':'الألمانية','es':'الإسبانية','ru':'الروسية','fa':'الفارسية','hi':'الهندية','pt':'البرتغالية','tr':'التركية','id':'الإندونيسية'}
MONTHS={'ar':'يناير فبراير مارس أبريل مايو يونيو يوليو أغسطس سبتمبر أكتوبر نوفمبر ديسمبر'.split(),'en':'January February March April May June July August September October November December'.split(),'fr':'janvier février mars avril mai juin juillet août septembre octobre novembre décembre'.split(),'de':'Januar Februar März April Mai Juni Juli August September Oktober November Dezember'.split(),'es':'enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre'.split(),'ru':'января февраля марта апреля мая июня июля августа сентября октября ноября декабря'.split(),'pt':'janeiro fevereiro março abril maio junho julho agosto setembro outubro novembro dezembro'.split(),'tr':'Ocak Şubat Mart Nisan Mayıs Haziran Temmuz Ağustos Eylül Ekim Kasım Aralık'.split(),'id':'Januari Februari Maret April Mei Juni Juli Agustus September Oktober November Desember'.split()}
HEAD={'ar':['أحداث','مواليد','وفيات'],'zh':['大事记','大事紀','出生','逝世'],'ja':['できごと','誕生日','忌日'],'ko':['사건','문화','탄생','사망'],'en':['events','births','deaths'],'fr':['événements','naissances','décès'],'de':['ereignisse','geboren','gestorben'],'es':['acontecimientos','nacimientos','fallecimientos'],'ru':['события','родились','скончались'],'pt':['eventos','nascimentos','falecimentos'],'tr':['olaylar','doğumlar','ölümler'],'id':['peristiwa','kelahiran','kematian'],'fa':['رویدادها','زادروزها','درگذشت‌ها'],'hi':['प्रमुख घटनाएँ','जन्म','निधन']}
def title(lang,m,d):
    if lang in ('zh','ja'): return f'{m}月{d}日'
    if lang=='ko': return f'{m}월 {d}일'
    if lang in MONTHS:
        s=MONTHS[lang][m-1]
        if lang=='en': return f'{s} {d}'
        if lang=='de': return f'{d}. {s}'
        if lang in ('es','pt'): return f'{d} de {s}'
        return f'{d} {s}'
    return None
def fetch(lang,m,d):
    base=f'https://{lang}.wikipedia.org'
    api=base+'/w/api.php'
    headers={'User-Agent':'WorldMemory/0.2 (desktop historical reader; https://github.com/aoc301972-dotcom/WorldMemory)'}
    t=title(lang,m,d)
    if not t:
        r=requests.get('https://en.wikipedia.org/w/api.php',params={'action':'query','titles':title('en',m,d),'prop':'langlinks','lllang':lang,'format':'json'},headers=headers,timeout=20);r.raise_for_status()
        p=next(iter(r.json()['query']['pages'].values()));t=p['langlinks'][0]['*']
    r=requests.get(api,params={'action':'parse','page':t,'prop':'text','redirects':1,'format':'json'},headers=headers,timeout=30);r.raise_for_status()
    p=r.json()['parse']; soup=BeautifulSoup(p['text']['*'],'html.parser')
    section=''; rows=[]
    for el in soup.find_all(['h2','h3','li']):
        if el.name=='h2':
            section=el.get_text(' ',strip=True).lower()
        elif el.name=='li' and any(h.lower() in section for h in HEAD[lang]) and not el.find_parent('li'):
            for x in el.select('sup.reference, .mw-editsection'): x.decompose()
            txt=el.get_text(' ',strip=True)
            if re.search(r'\d',txt) and len(txt)>5:
                rows.append({'lang':lang,'text':txt,'section':section,'url':base+'/wiki/'+requests.utils.quote(p['title'].replace(' ','_'))})
    return rows
def collect(m,d,languages):
    rows=[]; errors={}
    with ThreadPoolExecutor(max_workers=5) as pool:
        jobs={l:pool.submit(fetch,l,m,d) for l in languages}
        for l,f in jobs.items():
            try: rows.extend(f.result())
            except Exception as e: errors[l]=str(e)
    return rows,errors
