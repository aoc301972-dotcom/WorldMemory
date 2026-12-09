import sys,json,os,datetime,webbrowser
from pathlib import Path
from PySide6.QtCore import Qt,QThread,Signal,QDate
from PySide6.QtWidgets import *
from sources import collect,LANGS
from translator import translate_rows
from PySide6.QtGui import QIcon
ROOT=Path(os.getenv('LOCALAPPDATA',str(Path.home())))/'WorldMemory'
ROOT.mkdir(parents=True,exist_ok=True)
class Worker(QThread):
    done=Signal(object,object)
    progress=Signal(str)
    def __init__(self,m,d,langs):
        super().__init__();self.m=m;self.d=d;self.langs=langs
    def run(self):
        rows,errors=collect(self.m,self.d,self.langs) if self.m else ([],{})
        try:
            errors.update(translate_rows(rows,ROOT,self.progress.emit, self.langs if not self.m else None))
        except Exception as e:errors['translation']=str(e)
        self.done.emit(rows,errors)
class Window(QWidget):
    def __init__(self):
        super().__init__();self.setWindowTitle('ذاكرة العالم | في مثل هذا اليوم');self.resize(1100,750)
        self.setWindowIcon(QIcon(str(Path(__file__).resolve().parent/'world.ico')))
        self.setLayoutDirection(Qt.RightToLeft);self.rows=[];self.worker=None
        self.favfile=ROOT/'favorites.json'
        try:self.favs=json.loads(self.favfile.read_text(encoding='utf-8'))
        except Exception:self.favs=[]
        layout=QVBoxLayout(self)
        heading=QLabel('ذاكرة العالم — في مثل هذا اليوم');heading.setStyleSheet('font-size:28px;font-weight:bold;padding:16px');layout.addWidget(heading)
        bar=QHBoxLayout();layout.addLayout(bar)
        self.date=QDateEdit(QDate.currentDate());self.date.setCalendarPopup(True);self.date.setDisplayFormat('dd / MM / yyyy');bar.addWidget(self.date)
        self.lang=QComboBox();self.lang.addItem('جميع المصادر','all')
        for k,v in LANGS.items():self.lang.addItem(v,k)
        bar.addWidget(self.lang)
        self.load=QPushButton('جلب الأحداث');self.load.clicked.connect(self.fetch);bar.addWidget(self.load)
        b=QPushButton('المفضلة');b.clicked.connect(self.show_favs);bar.addWidget(b)
        b=QPushButton('تنزيل حزم الترجمة');b.clicked.connect(self.install_packs);bar.addWidget(b)
        self.search=QLineEdit();self.search.setPlaceholderText('ابحث بالعربية أو النص الأصلي');self.search.textChanged.connect(self.render);layout.addWidget(self.search)
        self.status=QLabel('اختر التاريخ ثم جلب الأحداث. تُنزّل حزم الترجمة عند الحاجة.');layout.addWidget(self.status)
        self.list=QListWidget();self.list.setWordWrap(True);layout.addWidget(self.list)
        self.list.itemDoubleClicked.connect(self.open_source)
        b=QPushButton('عرض النص الأصلي');b.clicked.connect(self.original);layout.addWidget(b)
        b=QPushButton('حفظ الحدث المحدد في المفضلة');b.clicked.connect(self.favorite);layout.addWidget(b)
        self.setStyleSheet('QWidget{background:#101b2c;color:#e6edf5;font-size:15px} QLineEdit,QComboBox,QDateEdit,QListWidget{background:#192b40;padding:8px;border:1px solid #40546a;border-radius:6px} QPushButton{background:#245b75;padding:10px;border-radius:6px} QListWidget::item{padding:12px;border-bottom:1px solid #40546a} QListWidget::item:selected{background:#376b85}')
    def original(self):
        i=self.list.currentItem()
        if i:QMessageBox.information(self,'النص الأصلي',i.data(Qt.UserRole)['text'])
    def install_packs(self):
        if self.worker and self.worker.isRunning():return
        lang=self.lang.currentData();langs=list(LANGS) if lang=='all' else [lang]
        self.load.setEnabled(False);self.worker=Worker(0,0,langs);self.worker.progress.connect(self.status.setText);self.worker.done.connect(self.packs_done);self.worker.start()
    def packs_done(self,rows,errors):
        self.load.setEnabled(True);self.status.setText('اكتمل طلب الحزم. المتعذر: '+(', '.join(errors) or 'لا شيء'))
    def fetch(self):
        if self.worker and self.worker.isRunning():return
        d=self.date.date();lang=self.lang.currentData();langs=list(LANGS) if lang=='all' else [lang]
        self.cache=ROOT/f'{d.month():02}-{d.day():02}-{lang}.json'
        if self.cache.exists():
            try:self.rows=json.loads(self.cache.read_text(encoding='utf-8'));self.render()
            except Exception:pass
        self.load.setEnabled(False);self.status.setText('جاري الاتصال بالمصادر...')
        self.worker=Worker(d.month(),d.day(),langs);self.worker.progress.connect(self.status.setText);self.worker.done.connect(self.received);self.worker.start()
    def received(self,rows,errors):
        if rows:
            self.rows=rows;self.cache.write_text(json.dumps(rows,ensure_ascii=False),encoding='utf-8')
        self.render();self.load.setEnabled(True)
        self.status.setText(f'الأحداث المسترجعة: {len(rows)} | المصادر المتعذرة: '+', '.join(LANGS.get(k,k) for k in errors))
    def render(self,*args):
        q=self.search.text().casefold();self.list.clear()
        for r in self.rows:
            label=LANGS.get(r['lang'],r['lang'])+' | '+(r.get('arabic') or (r['text'] if r['lang']=='ar' else 'الترجمة غير متاحة — اعرض النص الأصلي'))
            if q in label.casefold() or q in r['text'].casefold():
                i=QListWidgetItem(label);i.setData(Qt.UserRole,r);self.list.addItem(i)
    def open_source(self,item):webbrowser.open(item.data(Qt.UserRole)['url'])
    def favorite(self):
        i=self.list.currentItem()
        if i:
            r=i.data(Qt.UserRole)
            if r not in self.favs:self.favs.append(r);self.favfile.write_text(json.dumps(self.favs,ensure_ascii=False),encoding='utf-8')
    def show_favs(self):self.rows=self.favs.copy();self.render()
if __name__=='__main__':
    if '--self-test' in sys.argv:
        try:
            import sentencepiece, ctranslate2, argostranslate.translate
        except Exception:
            import traceback
            (ROOT/'self-test.log').write_text(traceback.format_exc(),encoding='utf-8')
            sys.exit(1)
        sys.exit(0)
    app=QApplication(sys.argv);w=Window();w.show();sys.exit(app.exec())
