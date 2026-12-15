"""CorelDRAW 2024 COM bridge for selecting template outlines and SVG handoff."""
import os, xml.etree.ElementTree as ET
from xml.sax.saxutils import escape

class CorelBridge:
    def __init__(self): self.app=None
    def connect(self):
        if os.name!='nt': raise RuntimeError('Integrasi COM CorelDRAW hanya tersedia di Windows.')
        try:
            import win32com.client
            try:
                self.app=win32com.client.gencache.EnsureDispatch('CorelDRAW.Application.25')
            except Exception:
                self.app=win32com.client.Dispatch('CorelDRAW.Application.25')
            self.app.Visible=True
            major=int(getattr(self.app,'VersionMajor',25))
            if major!=25: raise RuntimeError(f'CorelDRAW 2024 diperlukan (major version 25, terdeteksi {major}).')
            return str(getattr(self.app,'Version','CorelDRAW 2024'))
        except Exception as e: raise RuntimeError(f'Gagal menghubungkan CorelDRAW: {e}') from e
    def _enum(self,name,fallback):
        try:
            from win32com.client import constants
            value=getattr(constants,name)
            if value is not None:return value
        except Exception:
            pass
        return fallback
    def selection_count(self):
        if self.app is None:self.connect()
        sel=self.app.ActiveSelectionRange
        try:return int(sel.Count)
        except:return 0
    def read_selected_contours(self):
        """Capture closed curve outlines, including curve children inside groups."""
        if self.app is None:self.connect()
        sel=self.app.ActiveSelectionRange
        if int(sel.Count)<1: raise RuntimeError('Selection kosong. Pilih pola di CorelDRAW terlebih dahulu.')
        try:
            return self._read_selected_curves(sel)
        except Exception as curve_error:
            direct_error=curve_error
        temp=os.path.join(os.environ.get('TEMP','.'),'jat_selected_template.svg')
        try:
            doc = self.app.ActiveDocument
            cdr_svg=self._enum('cdrSVG',1345)
            cdr_selection=self._enum('cdrSelection',2)
            doc.Export(temp,cdr_svg,cdr_selection)
        except Exception as e:
            raise RuntimeError(
                'Corel tidak dapat membaca kontur kurva dari selection maupun mengekspor SVG. '
                'Pastikan outline pola berupa kurva tertutup, lalu coba pilih grupnya kembali. '
                f'Detail kurva: {direct_error}; detail export: {e}'
            ) from e
        if not os.path.exists(temp) or os.path.getsize(temp)==0:
            raise RuntimeError('Corel export SVG tidak menghasilkan file output. Detail kurva: '+str(direct_error))
        return self._parse_svg(temp)
    def _read_selected_curves(self,sel):
        """Read closed curve nodes recursively, ignoring text and other group contents."""
        contours=[]
        doc=self.app.ActiveDocument
        previous_unit=None
        try:
            previous_unit=doc.Unit
            doc.Unit=self._enum('cdrCentimeter',8)
        except Exception:
            previous_unit=None

        def leaf_shapes(shapes):
            for i in range(int(shapes.Count)):
                shape=shapes.Item(i+1)
                if int(shape.Type)==self._enum('cdrGroupShape',7):
                    for child in leaf_shapes(shape.Shapes):
                        yield child
                else:
                    yield shape

        try:
            for shape in leaf_shapes(sel):
                if int(shape.Type)!=self._enum('cdrCurveShape',3):
                    continue
                curve=shape.Curve
                if not bool(curve.Closed):
                    continue
                nodes=curve.Nodes
                pts=[]
                for n in range(int(nodes.Count)):
                    node=nodes.Item(n+1)
                    pts.append((float(node.PositionX),float(node.PositionY)))
                if len(pts)<3:
                    continue
                minx=min(x for x,y in pts); miny=min(y for x,y in pts)
                pts=[(x-minx,y-miny) for x,y in pts]
                contours.append({'name':f'Pattern {len(contours)+1}','kind':'panel','points':pts,'allow_180':True})
        finally:
            try:
                if previous_unit is not None:
                    doc.Unit=previous_unit
            except Exception:
                pass
        if not contours:
            raise RuntimeError('Tidak ada kurva tertutup yang terbaca. Teks ukuran dan objek non-kurva dilewati; ubah outline pola menjadi kurva.')
        return contours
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
        # Use ImportEx and explicitly finish the SVG import filter. ImportEx
        # returns a filter interface; Finish commits the imported vector data.
        try:
            import_filter = doc.ActiveLayer.ImportEx(
                os.path.abspath(svg_path), self._enum('cdrSVG', 1345)
            )
            import_filter.Finish()
        except Exception as e:
            raise RuntimeError(
                'Gagal mengirim layout SVG ke CorelDRAW melalui ActiveLayer.ImportEx. '
                'Pastikan dokumen aktif dan SVG valid. Detail: '+str(e)
            ) from e
        try:
            if int(doc.ActiveSelectionRange.Count) < 1:
                raise RuntimeError('Corel tidak memilih objek hasil import; import mungkin tidak selesai.')
        except AttributeError:
            pass
        return doc
    def generate_svg(self,placements,width,height,out_path):
        paths=[]
        for p in placements:
            points=' '.join(f'{x:.4f},{height-y:.4f}' for x,y in p.points)
            paths.append(f'<polygon points="{points}" fill="none" stroke="#111111" stroke-width="0.025" data-name="{escape(p.name)}"/>')
        svg=f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}cm" height="{height}cm" viewBox="0 0 {width} {height}">'+''.join(paths)+'</svg>'
        with open(out_path,'w',encoding='utf-8') as f:f.write(svg)
        return out_path
