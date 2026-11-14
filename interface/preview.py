from PySide6.QtCore import Qt
from PySide6.QtGui import QImage,QPixmap
from PySide6.QtWidgets import QScrollArea,QLabel
class Preview(QScrollArea):
    def __init__(self,title):
        super().__init__(); self.setWidgetResizable(False)
        self.label=QLabel(title+"\\nتصویری موجود نیست"); self.label.setAlignment(Qt.AlignCenter)
        self.label.setStyleSheet("background:#20242b;color:#d8dee9;border:1px solid #4b5563;")
        self.setWidget(self.label); self.arr=None; self.zoom=1.
    def set_array(self,arr):
        self.arr=arr.copy();self.refresh()
    def refresh(self):
        if self.arr is None:return
        h,w=self.arr.shape[:2];q=QImage(self.arr.data,w,h,3*w,QImage.Format_RGB888).copy()
        pm=QPixmap.fromImage(q); size=pm.size()*self.zoom
        self.label.setPixmap(pm.scaled(size,Qt.KeepAspectRatio,Qt.SmoothTransformation));self.label.resize(self.label.pixmap().size())
    def set_zoom(self,z):self.zoom=z;self.refresh()
