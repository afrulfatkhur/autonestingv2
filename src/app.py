import json, logging, os, sys, tempfile
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from nesting import Piece, RaglanNestingEngine, NestingError
from corel_bridge import CorelBridge

APP_DIR=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
logging.basicConfig(filename=os.path.join(APP_DIR,'jersey_auto_tool.log'),level=logging.INFO,
                    format='%(asctime)s %(levelname)s %(message)s')
GOLD='#D5AE53'; BG='#202226'; PANEL='#292C31'; FG='#F2F2F2'; MUTED='#A8ADB5'

class JerseyAutoTool(tk.Tk):
    def __init__(self):
        super().__init__(); self.title('Jersey Auto Tool'); self.geometry('1180x760'); self.minsize(940,620)
        self.configure(bg=BG); self.pieces=[]; self.placements=[]; self.corel=CorelBridge(); self.svg_path=None
        self._style(); self._ui()
    def _style(self):
        st=ttk.Style(self); st.theme_use('clam')
        st.configure('TFrame',background=BG); st.configure('Panel.TFrame',background=PANEL)
        st.configure('TLabel',background=BG,foreground=FG,font=('Segoe UI',10))
        st.configure('Panel.TLabel',background=PANEL,foreground=FG)
        st.configure('Gold.TButton',background=GOLD,foreground='#171717',font=('Segoe UI',10,'bold'),padding=8)
        st.map('Gold.TButton',background=[('active','#E6C66D')])
        st.configure('TButton',background='#393D44',foreground=FG,padding=7)
        st.configure('TEntry',fieldbackground='#34373D',foreground=FG)
    def _ui(self):
        top=tk.Frame(self,bg='#17191C',height=66); top.pack(fill='x'); top.pack_propagate(False)
        tk.Label(top,text='JERSEY AUTO TOOL',bg='#17191C',fg=GOLD,font=('Segoe UI',18,'bold')).pack(side='left',padx=22)
        tk.Label(top,text='RAGLAN SMART NESTING ENGINE',bg='#17191C',fg=MUTED,font=('Segoe UI',9)).pack(side='left',padx=8)
        self.status=tk.StringVar(value='COREL: DISCONNECTED  |  READY')
        tk.Label(top,textvariable=self.status,bg='#17191C',fg=MUTED,font=('Segoe UI',9)).pack(side='right',padx=20)
        nav=tk.Frame(self,bg=PANEL); nav.pack(fill='x')
        for text,cmd in [('1 CONNECT COREL',self.connect_corel),('2 SELECT MODE',self.select_mode),('3 SIZE TEMPLATE',self.sheet_settings),('4 SET TEMPLATE',self.load_sample),('5 IMPORT DATA',self.import_json),('6 GENERATE',self.generate),('7 PRINT SETTINGS',self.sheet_settings),('8 AUTO LAYOUT',self.export_and_import)]:
            tk.Button(nav,text=text,command=cmd,bg=PANEL,fg=GOLD,activebackground='#3B3E44',activeforeground=FG,
                     relief='flat',font=('Segoe UI',9,'bold'),padx=9,pady=11).pack(side='left')
        body=tk.Frame(self,bg=BG); body.pack(fill='both',expand=True,padx=14,pady=14)
        side=tk.Frame(body,bg=PANEL,width=280); side.pack(side='left',fill='y'); side.pack_propagate(False)
        tk.Label(side,text='PRODUCTION SETUP',bg=PANEL,fg=GOLD,font=('Segoe UI',12,'bold')).pack(anchor='w',padx=14,pady=(16,10))
        self.sheet_w=self._field(side,'Sheet width (mm)','1500'); self.sheet_h=self._field(side,'Sheet height (mm)','2500')
        self.margin=self._field(side,'Margin (mm)','5'); self.gap=self._field(side,'Contour gap (mm)','3'); self.step=self._field(side,'Search step (mm)','10')
        tk.Button(side,text='LOAD RAGLAN SAMPLE',command=self.load_sample,bg=GOLD,fg='#171717',font=('Segoe UI',10,'bold'),relief='flat').pack(fill='x',padx=14,pady=(14,6))
        tk.Button(side,text='IMPORT PIECES JSON',command=self.import_json,bg='#393D44',fg=FG,relief='flat').pack(fill='x',padx=14,pady=5)
        tk.Button(side,text='GENERATE NESTING',command=self.generate,bg='#393D44',fg=FG,relief='flat').pack(fill='x',padx=14,pady=5)
        tk.Button(side,text='EXPORT SVG',command=self.export_svg,bg='#393D44',fg=FG,relief='flat').pack(fill='x',padx=14,pady=5)
        tk.Button(side,text='IMPORT INTO COREL',command=self.export_and_import,bg='#393D44',fg=FG,relief='flat').pack(fill='x',padx=14,pady=5)
        self.summary=tk.StringVar(value='Pieces: 0 | Layout: not generated')
        tk.Label(side,textvariable=self.summary,bg=PANEL,fg=MUTED,wraplength=245,justify='left').pack(anchor='w',padx=14,pady=16)
        right=tk.Frame(body,bg=PANEL); right.pack(side='left',fill='both',expand=True,padx=(12,0))
        tk.Label(right,text='NESTING PREVIEW',bg=PANEL,fg=GOLD,font=('Segoe UI',12,'bold')).pack(anchor='w',padx=12,pady=10)
        self.canvas=tk.Canvas(right,bg='#17191C',highlightthickness=0); self.canvas.pack(fill='both',expand=True,padx=10,pady=(0,10))
        logframe=tk.Frame(self,bg='#17191C',height=90); logframe.pack(fill='x'); logframe.pack_propagate(False)
        tk.Label(logframe,text='ACTIVITY LOG',bg='#17191C',fg=GOLD,font=('Segoe UI',9,'bold')).pack(anchor='w',padx=12,pady=(5,0))
        self.logbox=tk.Text(logframe,bg='#17191C',fg='#C9CDD3',height=3,relief='flat',font=('Consolas',9)); self.logbox.pack(fill='both',expand=True,padx=12)
        self.log('Aplikasi siap. Import file kontur JSON atau muat sample untuk mencoba.')
    def _field(self,parent,label,default):
        tk.Label(parent,text=label,bg=PANEL,fg=MUTED,font=('Segoe UI',9)).pack(anchor='w',padx=14,pady=(6,2))
        e=tk.Entry(parent,bg='#34373D',fg=FG,insertbackground=FG,relief='flat'); e.insert(0,default); e.pack(fill='x',padx=14); return e
    def log(self,msg):
        self.logbox.insert('end',msg+'\n'); self.logbox.see('end'); logging.info(msg)
    def get_settings(self):
        return tuple(float(e.get()) for e in (self.sheet_w,self.sheet_h,self.margin,self.gap,self.step))
    def load_sample(self):
        # Illustrative simplified contours (millimetres) for preview/test. Replace with actual vector outlines.
        self.pieces=[
          Piece('Front','front',[(0,0),(260,0),(310,90),(285,470),(245,520),(15,520),(-25,470),(-50,90)],1,True),
          Piece('Back','back',[(0,0),(260,0),(310,90),(285,470),(245,520),(15,520),(-25,470),(-50,90)],1,True),
          Piece('Sleeve Left','sleeve',[(0,0),(210,35),(170,240),(35,205)],1,True),
          Piece('Sleeve Right','sleeve',[(0,0),(210,35),(170,240),(35,205)],1,True)]
        self.placements=[]; self.summary.set('Pieces: 4 | Sample loaded; generate layout.'); self.draw(); self.log('Raglan sample contour dimuat (sample bukan pola produksi final).')
    def import_json(self):
        path=filedialog.askopenfilename(filetypes=[('Jersey pieces JSON','*.json'),('All files','*.*')])
        if not path:return
        try:
            with open(path,encoding='utf-8') as f:data=json.load(f)
            arr=data.get('pieces',data) if isinstance(data,dict) else data
            new=[]
            for row in arr:
                pts=[(float(p[0]),float(p[1])) for p in row['points']]
                new.append(Piece(str(row['name']),str(row.get('kind','panel')),pts,int(row.get('quantity',1)),bool(row.get('allow_180',True))))
            self.pieces=new; self.placements=[]; self.summary.set(f'Pieces: {len(new)} | Data imported'); self.draw(); self.log(f'Imported {len(new)} contour definitions from {os.path.basename(path)}')
        except Exception as e: messagebox.showerror('Import failed',str(e)); self.log(f'ERROR import: {e}')
    def generate(self):
        if not self.pieces: messagebox.showwarning('No pieces','Load sample or import pieces JSON first.'); return
        try:
            w,h,m,g,s=self.get_settings(); engine=RaglanNestingEngine(w,h,m,g,s); self.placements=engine.nest(self.pieces)
            area=sum(abs((p.width*p.height)) for p in self.placements); utilization=area/(w*h)*100
            self.summary.set(f'{len(self.placements)} placements | Bounding-box utilization approx. {utilization:.1f}%')
            self.draw(); self.log(f'Nesting success: {len(self.placements)} placed. Box-utilization estimate {utilization:.1f}%')
        except Exception as e: messagebox.showerror('Nesting failed',str(e)); self.log(f'ERROR nesting: {e}')
    def draw(self):
        self.canvas.delete('all'); cw=max(self.canvas.winfo_width(),500); ch=max(self.canvas.winfo_height(),400)
        try:w,h,_,_,_=self.get_settings()
        except:w,h=1500,2500
        scale=min((cw-50)/w,(ch-50)/h); ox=(cw-w*scale)/2; oy=(ch-h*scale)/2
        self.canvas.create_rectangle(ox,oy,ox+w*scale,oy+h*scale,outline=GOLD,width=2)
        for i,p in enumerate(self.placements):
            pts=[(ox+x*scale,oy+(h-y)*scale) for x,y in p.points]
            flat=[v for xy in pts for v in xy]
            self.canvas.create_polygon(*flat,outline='#D5AE53',fill='#30343A',width=1.3)
            if pts:self.canvas.create_text(sum(x for x,y in pts)/len(pts),sum(y for x,y in pts)/len(pts),text=p.name,fill=FG,font=('Segoe UI',8))
    def connect_corel(self):
        try: version=self.corel.connect(); self.status.set(f'COREL: CONNECTED ({version})'); self.log(f'Connected to CorelDRAW {version}')
        except Exception as e: messagebox.showerror('Corel connection',str(e)); self.log(str(e))
    def select_mode(self): messagebox.showinfo('Mode','Raglan Smart Nesting aktif. Engine menggunakan contour polygon; rotasi 0°/180°.')
    def sheet_settings(self):
        try: vals=self.get_settings(); self.log(f'Sheet/print parameters: {vals} mm'); messagebox.showinfo('Print settings',f'Sheet: {vals[0]} × {vals[1]} mm\nMargin: {vals[2]} mm\nContour gap: {vals[3]} mm\nSearch step: {vals[4]} mm')
        except Exception as e: messagebox.showerror('Invalid settings',str(e))
    def export_svg(self):
        if not self.placements: messagebox.showwarning('No layout','Generate nesting first.'); return
        path=filedialog.asksaveasfilename(defaultextension='.svg',filetypes=[('SVG vector','*.svg')],initialfile='jersey-nesting.svg')
        if not path:return
        try:
            w,h,_,_,_=self.get_settings(); self.corel.generate_svg(self.placements,w,h,path); self.svg_path=path; self.log(f'SVG exported: {path}'); messagebox.showinfo('Export complete','SVG contour layout exported.')
        except Exception as e: messagebox.showerror('Export failed',str(e)); self.log(str(e))
    def export_and_import(self):
        if not self.placements: self.generate()
        if not self.placements:return
        try:
            w,h,_,_,_=self.get_settings(); tmp=os.path.join(tempfile.gettempdir(),'jersey_auto_tool_layout.svg')
            self.corel.generate_svg(self.placements,w,h,tmp); self.corel.import_svg(tmp)
            self.status.set('COREL: CONNECTED | SVG LAYOUT IMPORTED'); self.log('Vector SVG layout imported to active CorelDRAW document.')
        except Exception as e: messagebox.showerror('Corel layout import',str(e)); self.log(f'ERROR Corel import: {e}')

if __name__=='__main__': JerseyAutoTool().mainloop()
