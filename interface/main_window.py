from pathlib import Path
import cv2
from PySide6.QtCore import Qt,QThread,Signal
from PySide6.QtWidgets import *
from engine.image_loader import load_image
from engine.hybrid_engine import hybrid_resize
from engine.standard_engine import standard_resize
from engine.image_analyzer import importance_map
from engine.validation import validate_result,validate_saved_file
from export.image_exporter import export_image,export_report
from .preview import Preview
# Common carpet/rug formats. These are nominal dimensions; actual loom and
# market dimensions can vary by region and manufacturer.
PHYSICAL={
    "قالیچه 1.5 × 2.25 m (3.38 m²)":(1.5,2.25),
    "کناره 1 × 3 m (3 m²)":(1.,3.),
    "کناره 1 × 4 m (4 m²)":(1.,4.),
    "کناره 1 × 5 m (5 m²)":(1.,5.),
    "کناره 1 × 6 m (6 m²)":(1.,6.),
    "۶ متری 2 × 3 m (6 m²)":(2.,3.),
    "۹ متری 2.5 × 3.5 m (8.75 m²)":(2.5,3.5),
    "۹ متری 3 × 3 m (9 m²)":(3.,3.),
    "۹ متری 3.6 × 2.5 m (9 m²)":(3.6,2.5),
    "۱۲ متری 3 × 4 m (12 m²)":(3.,4.),
    "۱۲ متری 4.8 × 2.5 m (12 m²)":(4.8,2.5),
    "۱۵ متری 3 × 5 m (15 m²)":(3.,5.),
    "۱۸ متری 3.5 × 5 m (17.5 m²)":(3.5,5.),
    "۲۰ متری 4 × 5 m (20 m²)":(4.,5.),
    "۲۴ متری 4 × 6 m (24 m²)":(4.,6.),
}
class Worker(QThread):
    done=Signal(object);failed=Signal(str)
    def __init__(self,args):super().__init__();self.args=args
    def run(self):
        try:
            image,size,method,src,dst,sym,limit=self.args;out={}
            if method in ("Standard","Both"):
                a=standard_resize(image,size);out["Standard"]={"image":a,"importance":importance_map(image),"validation":validate_result(image,a,size),"warnings":[]}
            if method in ("Hybrid","Both"):out["Hybrid"]=hybrid_resize(image,size,src,dst,sym,limit)
            self.done.emit(out)
        except Exception as e:self.failed.emit(str(e))
class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__();self.setWindowTitle("Carpet Map Resizer — نسخه 1.1");self.resize(1420,930)
        self.image=None;self.path=None;self.results={};self.active="Hybrid";self._build()
    def _build(self):
        c=QWidget();self.setCentralWidget(c);root=QVBoxLayout(c)
        title=QLabel("Carpet Map Resizer | نسخه 1.1");title.setStyleSheet("font-size:22px;font-weight:bold;padding:8px");root.addWidget(title)
        row=QHBoxLayout();b=QPushButton("بارگذاری تصویر");b.clicked.connect(self.open_file);row.addWidget(b)
        self.filename=QLabel("فایلی انتخاب نشده");row.addWidget(self.filename,1);self.meta=QLabel("");row.addWidget(self.meta);root.addLayout(row)
        box=QGroupBox("تنظیمات تبدیل");g=QGridLayout(box)
        self.src=QComboBox();self.src.addItems(list(PHYSICAL));self.dst=QComboBox();self.dst.addItems(list(PHYSICAL))
        self.method=QComboBox();self.method.addItems(["Hybrid","Standard","Both"])
        self.w=QSpinBox();self.w.setRange(1,30000);self.h=QSpinBox();self.h.setRange(1,30000)
        self.lock=QCheckBox("قفل نسبت تصویر دستی (نادیده‌گرفتن نسبت فیزیکی مقصد)");self.lock.setChecked(False);self.sym=QCheckBox("حفظ تقارن در صورت تشخیص");self.sym.setChecked(True)
        self.overlay=QCheckBox("نمایش نقشه اهمیت");self.limit=QDoubleSpinBox();self.limit.setRange(0,100);self.limit.setValue(25);self.limit.setSuffix("%")
        self.limit.setEnabled(True)
        self.limit.setToolTip("حداکثر تغییر هر بُعد هندسی نسبت به تصویر ورودی؛ مقدار انتخابی به موتور Hybrid اعمال می‌شود.")
        labels=[("سایز فرش ورودی",self.src),("سایز فرش خروجی",self.dst),("روش پردازش",self.method),("عرض خروجی px",self.w),("ارتفاع خروجی px",self.h)]
        for i,(lab,widget) in enumerate(labels):g.addWidget(QLabel(lab),i//2,(i%2)*2);g.addWidget(widget,i//2,(i%2)*2+1)
        g.addWidget(self.lock,3,0);g.addWidget(self.sym,3,1);g.addWidget(self.overlay,3,2);g.addWidget(QLabel("حد تغییر هندسی"),4,0);g.addWidget(self.limit,4,1);root.addWidget(box)
        self.info=QLabel("رزولوشن ورودی: — | رزولوشن پیشنهادی خروجی: —");root.addWidget(self.info)
        self.dst.currentTextChanged.connect(self._suggest_output_size)
        self.src.currentTextChanged.connect(self._suggest_output_size)
        split=QSplitter(Qt.Horizontal);self.left=Preview("تصویر اصلی");self.right=Preview("خروجی");split.addWidget(self.left);split.addWidget(self.right);root.addWidget(split,1)
        self.left.horizontalScrollBar().valueChanged.connect(self.right.horizontalScrollBar().setValue)
        self.left.verticalScrollBar().valueChanged.connect(self.right.verticalScrollBar().setValue)
        row=QHBoxLayout();self.zoom=QSlider(Qt.Horizontal);self.zoom.setRange(25,300);self.zoom.setValue(100);self.zoom.valueChanged.connect(self._zoom)
        row.addWidget(QLabel("زوم همگام"));row.addWidget(self.zoom,1)
        run=QPushButton("اجرای پردازش");run.clicked.connect(self.process);self.run=run;row.addWidget(run)
        save=QPushButton("ذخیره خروجی");save.clicked.connect(self.save_current);self.save=save;self.save.setEnabled(False);row.addWidget(save)
        both=QPushButton("ذخیره هر دو روش");both.clicked.connect(self.save_both);self.both=both;self.both.setEnabled(False);row.addWidget(both);root.addLayout(row)
        row=QHBoxLayout()
        for name in ("Standard","Hybrid"):
            b=QPushButton("نمایش "+name);b.clicked.connect(lambda checked=False,n=name:self.show_method(n));row.addWidget(b)
        root.addLayout(row)
        self.report=QLabel("گزارش و هشدارها");self.report.setWordWrap(True);self.report.setStyleSheet("padding:8px;background:#252b36;border-radius:6px");root.addWidget(self.report)
        self.progress=QProgressBar();self.progress.setRange(0,0);self.progress.hide();root.addWidget(self.progress)
        self.setStatusBar(QStatusBar())
        self.setStyleSheet("QMainWindow,QWidget{background:#171a21;color:#e5e9f0;font-size:13px} QGroupBox{border:1px solid #4b5563;border-radius:8px;margin-top:8px;padding:10px} QPushButton{background:#356ac3;color:white;padding:8px 13px;border:0;border-radius:6px} QComboBox,QSpinBox,QDoubleSpinBox{background:#252b36;padding:6px;border:1px solid #4b5563;border-radius:5px}")
    def open_file(self):
        p,_=QFileDialog.getOpenFileName(self,"انتخاب نقشه فرش","","Images (*.png *.jpg *.jpeg *.bmp *.tif *.tiff)")
        if not p:return
        try:
            self.image,meta=load_image(p);self.path=p;self.results={};h,w=self.image.shape[:2]
            self.w.setValue(w);self.h.setValue(h);self._suggest_output_size();self.left.set_array(self.image);self.right.arr=None;self.right.label.setText("خروجی هنوز تولید نشده")
            self.filename.setText(Path(p).name);self.meta.setText(f"{meta['format']} | {meta['mode']}")
            self.info.setText(f"ورودی: {w:,} × {h:,} px | خروجی پیش‌فرض: {w:,} × {h:,} px")
            self.save.setEnabled(False);self.both.setEnabled(False);self.report.setText("رزولوشن خروجی از تصویر جدید دوباره محاسبه شد.")
        except Exception as e:QMessageBox.critical(self,"خطای بارگذاری",str(e))
    def _suggest_output_size(self, *_):
        if self.image is None:
            return
        area = self.image.shape[1] * self.image.shape[0]
        tw, th = PHYSICAL[self.dst.currentText()]
        ratio = tw / th
        import math
        suggested_w = max(2, round(math.sqrt(area * ratio)))
        suggested_h = max(2, round(math.sqrt(area / ratio)))
        self.w.blockSignals(True); self.h.blockSignals(True)
        self.w.setValue(suggested_w); self.h.setValue(suggested_h)
        self.w.blockSignals(False); self.h.blockSignals(False)
        self.info.setText(
            f"ورودی: {self.image.shape[1]:,} × {self.image.shape[0]:,} px | "
            f"خروجی پیشنهادی متناسب با نسبت فیزیکی مقصد: {suggested_w:,} × {suggested_h:,} px "
            f"(نسبت {ratio:.3f}، تعداد پیکسل تقریباً ثابت)"
        )
    def _zoom(self,v):
        self.left.set_zoom(v/100);self.right.set_zoom(v/100)
    def process(self):
        if self.image is None:QMessageBox.information(self,"تصویر لازم است","ابتدا تصویر را بارگذاری کنید.");return
        source_ratio = self.image.shape[1] / self.image.shape[0]
        requested_ratio = self.w.value() / self.h.value()
        target_ratio = PHYSICAL[self.dst.currentText()][0] / PHYSICAL[self.dst.currentText()][1]
        if self.lock.isChecked():
            self.h.setValue(max(1, round(self.w.value() / source_ratio)))
            requested_ratio = self.w.value() / self.h.value()
        if abs(requested_ratio / target_ratio - 1) > .01:
            answer = QMessageBox.warning(self, "هشدار نسبت فیزیکی مقصد",
                "نسبت پیکسلی خروجی با نسبت فیزیکی مقصد یکسان نیست. در این حالت تبدیل ۳×۴ به ۳×۳ به‌طور دقیق در نسبت خروجی منعکس نمی‌شود. ادامه می‌دهید؟",
                QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
            if answer != QMessageBox.Yes:
                return
        args=(self.image.copy(),(self.w.value(),self.h.value()),self.method.currentText(),PHYSICAL[self.src.currentText()],PHYSICAL[self.dst.currentText()],self.sym.isChecked(),self.limit.value()/100.0)
        self.run.setEnabled(False);self.progress.show();self.report.setText("در حال پردازش…")
        self.worker=Worker(args);self.worker.done.connect(self.finished);self.worker.failed.connect(self.failed);self.worker.start()
    def finished(self,results):
        self.results=results;self.run.setEnabled(True);self.progress.hide();self.show_method("Hybrid" if "Hybrid" in results else "Standard")
        self.save.setEnabled(True);self.both.setEnabled(len(results)>1);lines=[]
        for name,r in results.items():
            lines.append(f"{name}: {r['image'].shape[1]}×{r['image'].shape[0]} px | ابعاد معتبر: {r['validation']['dimensions_ok']}")
            lines.extend(r.get("warnings",[]));lines.extend(r["validation"].get("warnings",[]))
            lines.append("وضعیت کنترل کیفیت: " + r["validation"].get("status", "نامشخص"))
            if name=="Hybrid":
                s=r["symmetry"];lines.append(f"تقارن {s['axis']}، امتیاز {s['score']:.3f}، تشخیص {'بله' if s['detected'] else 'نامطمئن'}")
                lines.append(f"ابعاد میانی با محدودیت ±{r.get('geometric_limit_percent', 25):g}%: {r['intermediate_size'][0]}×{r['intermediate_size'][1]}")
                d=r.get("physical_density",{}).get("target",{})
                if d: lines.append(f"تراکم پیکسلی مقصد: {d['x_px_per_m']:.1f} × {d['y_px_per_m']:.1f} پیکسل بر متر")
                gc=r.get("geometry_check",{})
                if gc: lines.append(f"کنترل نسبت فیزیکی مقصد: {'منطبق' if gc['matches_target'] else 'نامنطبق'} | اختلاف: {gc['aspect_ratio_error_percent']:.2f}%")
        self.report.setText("\n".join(dict.fromkeys(lines)));self.statusBar().showMessage("پردازش تمام شد")
    def failed(self,msg):
        self.run.setEnabled(True);self.progress.hide();QMessageBox.critical(self,"خطای پردازش",msg)
    def show_method(self,name):
        if name not in self.results:return
        self.active=name;r=self.results[name];a=r["image"]
        if self.overlay.isChecked():
            imp=cv2.resize(r["importance"],(a.shape[1],a.shape[0]));heat=cv2.cvtColor(cv2.applyColorMap((imp*255).astype("uint8"),cv2.COLORMAP_TURBO),cv2.COLOR_BGR2RGB)
            a=cv2.addWeighted(a,.68,heat,.32,0)
        self.right.set_array(a)
    def save_current(self):
        if self.active not in self.results:return
        p,_=QFileDialog.getSaveFileName(self,"ذخیره خروجی",Path(self.path).stem+"_"+self.active.lower()+".png","PNG (*.png);;JPEG (*.jpg *.jpeg)")
        if not p:return
        if not Path(p).suffix:p+=".png"
        try:
            r=self.results[self.active];export_image(p,r["image"]);check=validate_saved_file(p,(r["image"].shape[1],r["image"].shape[0]))
            if not check["valid"]:raise RuntimeError("کنترل ابعاد فایل ناموفق بود.")
            if check["format"] == "JPEG":
                QMessageBox.warning(self, "خروجی بااتلاف", "JPEG فشرده‌سازی بااتلاف دارد؛ برای آرشیو و تولید، PNG توصیه می‌شود.")
            export_report(str(Path(p).with_suffix(".json")),r);QMessageBox.information(self,"ذخیره شد",f"فایل و گزارش ذخیره شدند: {check}")
        except Exception as e:QMessageBox.critical(self,"خطای ذخیره",str(e))
    def save_both(self):
        if not self.results:return
        folder=QFileDialog.getExistingDirectory(self,"انتخاب پوشه خروجی")
        if not folder:return
        try:
            for name,r in self.results.items():
                base=Path(folder)/(Path(self.path).stem+"_"+name.lower());export_image(str(base.with_suffix(".png")),r["image"]);export_report(str(base.with_suffix(".json")),r)
            QMessageBox.information(self,"ذخیره شد","خروجی و گزارش هر دو روش ذخیره شدند.")
        except Exception as e:QMessageBox.critical(self,"خطای ذخیره",str(e))
