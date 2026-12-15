"""CorelDRAW 2024 COM bridge for selecting template outlines and SVG handoff."""
import os, xml.etree.ElementTree as ET
from xml.sax.saxutils import escape

class CorelBridge:
    def __init__(self): self.app=None
    def connect(self):
        if os.name!='nt': raise RuntimeError('Integrasi COM CorelDRAW hanya tersedia di Windows.')
        try:
            import win32com.client
            self.app=win32com.client.Dispatch('CorelDRAW.Application.25'); self.app.Visible=True
            major=int(getattr(self.app,'VersionMajor',25))
            if major!=25: raise RuntimeError(f'CorelDRAW 2024 diperlukan (major version 25, terdeteksi {major}).')
            return str(getattr(self.app,'Version','CorelDRAW 2024'))
        except Exception as e: raise RuntimeError(f'Gagal menghubungkan CorelDRAW: {e}') from e
    def selection_count(self):
        if self.app is None:self.connect()
        sel=self.app.ActiveSelectionRange
        try:return int(sel.Count)
        except:return 0
    def read_selected_contours(self):
        """Capture selected closed shapes via Corel's SVG export, then sample SVG path geometry."""
        if self.app is None:self.connect()
        sel=self.app.ActiveSelectionRange
        if int(sel.Count)<1: raise RuntimeError('Selection kosong. Pilih pola di CorelDRAW terlebih dahulu.')
        temp=os.path.join(os.environ.get('TEMP','.'),'jat_selected_template.svg')
        # Export is a Document.ExportEx method (not ShapeRange.Export).
        # Export range cdrSelection limits the output to selected objects.
        try:
            doc = self.app.ActiveDocument
            # Numeric values from CorelDRAW 2024 enums:
            # cdrSVG = 1345, cdrSelection = 2.
            # win32com.client.constants may not expose typelib constants on
            # installations where makepy has not generated the cache.
            # Document.Export is the direct export API; ExportEx returns a
            # filter COM interface and can fail marshaling under pywin32.
            doc.Export(temp, 1345, 2)()
        except Exception as e:
            raise RuntimeError(
                'Corel gagal export selection ke SVG melalui Document.ExportEx. '
                'Pastikan objek pola terseleksi dan dokumen aktif. Detail: '+str(e)
            ) from e
        if not os.path.exists(temp) or os.path.getsize(temp)==0:
            raise RuntimeError('Corel export SVG tidak menghasilkan file output.')
        return self._parse_svg(temp)
    def _parse_svg(self,path):
        try: root=ET.parse(path).getroot()
        except Exception as e: raise RuntimeError('SVG selection tidak dapat dibaca: '+str(e))
        ns={'svg':'http://www.w3.org/2000/svg'}; contours=[]
        try:
            from svgpathtools import parse_path
        except ImportError: parse_path=None
        def points_from_path(d):
            if not parse_path: raise RuntimeError('Dependensi svgpathtools belum terpasang.')
            pathobj=parse_path(d); pts=[]
            for segment in pathobj:
                steps=max(3,min(60,int(segment.length(error=1e-2)/2)+1))
                for i in range(steps):
                    z=segment.point(i/steps); pts.append((float(z.real),float(-z.imag)))
            if len(pts)>3 and abs(pts[0][0]-pts[-1][0])<1e-3 and abs(pts[0][1]-pts[-1][1])<1e-3:pts.pop()
            return pts
        for el in root.iter():
            tag=el.tag.split('}')[-1].lower(); pts=[]
            if tag=='polygon' or tag=='polyline':
                raw=el.attrib.get('points','').replace(',',' ').split()
                vals=[float(v) for v in raw]
                pts=[(vals[i],-vals[i+1]) for i in range(0,len(vals)-1,2)]
            elif tag=='path' and el.attrib.get('d'):
                pts=points_from_path(el.attrib['d'])
            elif tag=='rect':
                x=float(el.attrib.get('x',0)); y=float(el.attrib.get('y',0)); w=float(el.attrib.get('width',0)); h=float(el.attrib.get('height',0))
                pts=[(x,-y),(x+w,-y),(x+w,-y-h),(x,-y-h)]
            if len(pts)>=3:
                minx=min(x for x,y in pts); miny=min(y for x,y in pts)
                # SVG exported by Corel uses document units; convert pixels (96 dpi) to cm.
                pts=[((x-minx)*2.54/96,(y-miny)*2.54/96) for x,y in pts]
                contours.append({'name':el.attrib.get('id') or f'Pattern {len(contours)+1}','kind':'panel','points':pts,'allow_180':True})
        if not contours: raise RuntimeError('Tidak ada polygon/path tertutup yang berhasil diambil dari SVG. Periksa export SVG Corel.')
        return contours
    def import_svg(self,svg_path):
        if self.app is None:self.connect()
        doc=self.app.ActiveDocument
        if doc is None:doc=self.app.CreateDocument()
        doc.ActiveLayer.Import(os.path.abspath(svg_path)); return doc
    def generate_svg(self,placements,width,height,out_path):
        paths=[]
        for p in placements:
            points=' '.join(f'{x:.4f},{height-y:.4f}' for x,y in p.points)
            paths.append(f'<polygon points="{points}" fill="none" stroke="#111111" stroke-width="0.025" data-name="{escape(p.name)}"/>')
        svg=f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}cm" height="{height}cm" viewBox="0 0 {width} {height}">'+''.join(paths)+'</svg>'
        with open(out_path,'w',encoding='utf-8') as f:f.write(svg)
        return out_path
