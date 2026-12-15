"""Windows CorelDRAW COM bridge. SVG import keeps contours as vector curves."""
import os, tempfile
from xml.sax.saxutils import escape

class CorelBridge:
    def __init__(self): self.app=None
    def connect(self):
        if os.name != 'nt': raise RuntimeError('Integrasi COM CorelDRAW hanya tersedia di Windows.')
        try:
            import win32com.client
            self.app=win32com.client.Dispatch('CorelDRAW.Application.25')
            self.app.Visible=True
            major=int(getattr(self.app,'VersionMajor',25))
            if major != 25:
                raise RuntimeError(f'Version Corel tidak sesuai target 2024 (major {major}).')
            return str(getattr(self.app,'Version','CorelDRAW 2024'))
        except Exception as e: raise RuntimeError(f'Gagal menghubungkan CorelDRAW: {e}') from e
    def import_svg(self, svg_path):
        if self.app is None: self.connect()
        doc=self.app.ActiveDocument
        if doc is None: doc=self.app.CreateDocument()
        doc.ActiveLayer.Import(os.path.abspath(svg_path))
        return doc
    def generate_svg(self, placements, width, height, out_path):
        paths=[]
        for p in placements:
            points=' '.join(f'{x:.3f},{height-y:.3f}' for x,y in p.points)
            paths.append(f'<polygon points="{points}" fill="none" stroke="#111111" stroke-width="0.025" data-name="{escape(p.name)}"/>')
        svg=f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}cm" height="{height}cm" viewBox="0 0 {width} {height}">'+''.join(paths)+'</svg>'
        with open(out_path,'w',encoding='utf-8') as f: f.write(svg)
        return out_path
