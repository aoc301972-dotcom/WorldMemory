import sqlite3
from pathlib import Path

def translate_rows(rows, root, progress=lambda s:None, languages=None):
    import argostranslate.package as pkg
    import argostranslate.translate as tr
    db=sqlite3.connect(str(Path(root)/'translations.sqlite'))
    db.execute('CREATE TABLE IF NOT EXISTS translations (lang TEXT, original TEXT, arabic TEXT, PRIMARY KEY(lang,original))')
    errors={}
    index=None
    def ensure(a,b):
        nonlocal index
        if a==b:return
        if any(p.from_code==a and p.to_code==b for p in pkg.get_installed_packages()):return
        if index is None:
            pkg.update_package_index()
            index=pkg.get_available_packages()
        p=next((p for p in index if p.from_code==a and p.to_code==b),None)
        if p is None:raise RuntimeError(f'No package {a}-{b}')
        progress(f'تنزيل حزمة الترجمة {a} → {b}')
        pkg.install_from_path(p.download())
    def prepare(a):
        if a=='ar':return
        try:ensure(a,'ar')
        except Exception:
            ensure(a,'en');ensure('en','ar')
    try:
        for a in (languages or sorted({r['lang'] for r in rows})):
            if a=='ar':continue
            pending=[r for r in rows if r['lang']==a and not r.get('arabic')]
            for r in pending[:]:
                hit=db.execute('SELECT arabic FROM translations WHERE lang=? AND original=?',(a,r['text'])).fetchone()
                if hit:r['arabic']=hit[0];pending.remove(r)
            if not pending and languages is None:continue
            try:
                prepare(a)
                for i,r in enumerate(pending):
                    progress(f'ترجمة {a}: {i+1}/{len(pending)}')
                    try:
                        s=tr.translate(r['text'],a,'ar')
                        if not s.strip():raise ValueError('Empty translation')
                        r['arabic']=s
                        db.execute('INSERT OR REPLACE INTO translations VALUES (?,?,?)',(a,r['text'],s));db.commit()
                    except Exception as e:errors[a]=str(e)
            except Exception as e:errors[a]=str(e)
        for r in rows:
            if r['lang']=='ar':r['arabic']=r['text']
        return errors
    finally:db.close()
