import csv, json, logging, os, tempfile, tkinter as tk
from tkinter import ttk, filedialog, messagebox
from nesting import Piece, RaglanNestingEngine
from corel_bridge import CorelBridge

APP_DIR=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
logging.basicConfig(filename=os.path.join(APP_DIR,'jersey_auto_tool.log'),level=logging.INFO,format='%(asctime)s %(levelname)s %(message)s')
GOLD='#D5AE53'; BG='#202226'; PANEL='#292C31'; FG='#F2F2F2'; MUTED='#A8ADB5'

class JerseyAutoTool(tk.Tk):
    def __init__(self):
        super().__init__(); self.title('Jersey Auto Tool — Corel Template Nesting'); self.geometry('1180x760'); self.minsize(940,620)
        self.configure(bg=BG); self.template=[]; self.order_data=[]; self.placements=[]; self.corel=CorelBridge(); self._style(); self._ui()
    def _style(self):
        st=ttk.Style(self); st.theme_use('clam'); st.configure('TFrame',background=BG); st.configure('TLabel',background=BG,foreground=FG,font=('Segoe UI',10))
        st.configure('TButton',background='#393D44',foreground=FG,padding=7); st.configure('TEntry',fieldbackground='#34373D',foreground=FG)
    def _ui(self):
        top=tk.Frame(self,bg='#17191C',height=66); top.pack(fill='x'); top.pack_propagate(False)
        tk.Label(top,text='JERSEY AUTO TOOL',bg='#17191C',fg=GOLD,font=('Segoe UI',18,'bold')).pack(side='left',padx=22)
        tk.Label(top,text='COREL TEMPLATE • RAGLAN SMART NESTING',bg='#17191C',fg=MUTED,font=('Segoe UI',9)).pack(side='left',padx=8)
        self.status=tk.StringVar(value='COREL: DISCONNECTED | TEMPLATE: NONE')
        tk.Label(top,textvariable=self.status,bg='#17191C',fg=MUTED,font=('Segoe UI',9)).pack(side='right',padx=20)
        nav=tk.Frame(self,bg=PANEL); nav.pack(fill='x')
        for label,cmd in [('1 CONNECT COREL',self.connect_corel),('2 SELECT TEMPLATE',self.select_template),('3 SET TEMPLATE',self.set_template),('4 CANVAS',self.canvas_settings),('5 IMPORT EXCEL',self.import_excel),('6 INPUT QTY',self.input_qty),('7 GENERATE',self.generate),('8 AUTO LAYOUT',self.auto_layout)]:
            tk.Button(nav,text=label,command=cmd,bg=PANEL,fg=GOLD,activebackground='#3B3E44',activeforeground=FG,relief='flat',font=('Segoe UI',9,'bold'),padx=8,pady=11).pack(side='left')
        body=tk.Frame(self,bg=BG); body.pack(fill='both',expand=True,padx=14,pady=14)
        side=tk.Frame(body,bg=PANEL,width=280); side.pack(side='left',fill='y'); side.pack_propagate(False)
        tk.Label(side,text='CANVAS SETUP (CM)',bg=PANEL,fg=GOLD,font=('Segoe UI',12,'bold')).pack(anchor='w',padx=14,pady=(16,10))
        self.sheet_w=self.field(side,'Fabric width','150'); self.sheet_h=self.field(side,'Canvas length','250'); self.margin=self.field(side,'Margin','0.5'); self.gap=self.field(side,'Piece gap','0.3'); self.step=self.field(side,'Search step','1')
        tk.Label(side,text='ORDER DATA',bg=PANEL,fg=GOLD,font=('Segoe UI',11,'bold')).pack(anchor='w',padx=14,pady=(18,5))
        self.data_summary=tk.StringVar(value='No order data loaded')
        tk.Label(side,textvariable=self.data_summary,bg=PANEL,fg=MUTED,wraplength=245,justify='left').pack(anchor='w',padx=14)
        for label,cmd in [('SET TEMPLATE FROM COREL',self.set_template),('IMPORT EXCEL ORDER',self.import_excel),('INPUT SIZE QUANTITY',self.input_qty),('GENERATE NESTING',self.generate),('SEND LAYOUT TO COREL',self.auto_layout)]:
            tk.Button(side,text=label,command=cmd,bg=GOLD if label=='GENERATE NESTING' else '#393D44',fg='#171717' if label=='GENERATE NESTING' else FG,relief='flat').pack(fill='x',padx=14,pady=5)
        self.summary=tk.StringVar(value='Template: not set | Layout: not generated')
        tk.Label(side,textvariable=self.summary,bg=PANEL,fg=MUTED,wraplength=245,justify='left').pack(anchor='w',padx=14,pady=12)
        right=tk.Frame(body,bg=PANEL); right.pack(side='left',fill='both',expand=True,padx=(12,0))
        tk.Label(right,text='AUTO LAYOUT PREVIEW',bg=PANEL,fg=GOLD,font=('Segoe UI',12,'bold')).pack(anchor='w',padx=12,pady=10)
        self.canvas=tk.Canvas(right,bg='#17191C',highlightthickness=0); self.canvas.pack(fill='both',expand=True,padx=10,pady=(0,10))
        logframe=tk.Frame(self,bg='#17191C',height=90); logframe.pack(fill='x'); logframe.pack_propagate(False)
        tk.Label(logframe,text='ACTIVITY LOG',bg='#17191C',fg=GOLD,font=('Segoe UI',9,'bold')).pack(anchor='w',padx=12,pady=(5,0))
        self.logbox=tk.Text(logframe,bg='#17191C',fg='#C9CDD3',height=3,relief='flat',font=('Consolas',9)); self.logbox.pack(fill='both',expand=True,padx=12)
        self.log('Connect CorelDRAW, select pattern shapes, then SET TEMPLATE.')
    def field(self,parent,label,default):
        tk.Label(parent,text=label,bg=PANEL,fg=MUTED,font=('Segoe UI',9)).pack(anchor='w',padx=14,pady=(6,2))
        e=tk.Entry(parent,bg='#34373D',fg=FG,insertbackground=FG,relief='flat'); e.insert(0,default); e.pack(fill='x',padx=14); return e
    def log(self,msg): self.logbox.insert('end',msg+'\n'); self.logbox.see('end'); logging.info(msg)
    def settings(self): return tuple(float(e.get()) for e in (self.sheet_w,self.sheet_h,self.margin,self.gap,self.step))
    def connect_corel(self):
        try: v=self.corel.connect(); self.status.set('COREL: CONNECTED ('+v+')'); self.log('Connected to CorelDRAW '+v)
        except Exception as e: messagebox.showerror('Corel connection',str(e)); self.log(str(e))
    def select_template(self):
        try:
            if not self.corel.app: self.connect_corel()
            if not self.corel.app: return
            count=self.corel.selection_count()
            messagebox.showinfo('Select Template',f'In CorelDRAW, select the pattern shapes you want to use.\nCurrently selected: {count} shape(s).\n\nAfter selecting, click SET TEMPLATE.')
            self.log(f'Corel selection currently contains {count} shape(s).')
        except Exception as e: messagebox.showerror('Select template',str(e))
    def set_template(self):
        try:
            if not self.corel.app: self.connect_corel()
            if not self.corel.app:return
            self.template=self.corel.read_selected_contours()
            if not self.template: raise ValueError('Tidak ditemukan kontur tertutup dari selection. Select outline shapes in CorelDRAW.')
            self.placements=[]; self.summary.set(f'Template set: {len(self.template)} contour(s)'); self.status.set(f'COREL: CONNECTED | TEMPLATE: {len(self.template)} SHAPES')
            self.draw(); self.log(f'Template captured from Corel selection: {len(self.template)} contours.')
            messagebox.showinfo('Template set',f'{len(self.template)} contour(s) berhasil diambil sebagai template. Import Excel atau input jumlah.')
        except Exception as e: messagebox.showerror('Set template',str(e)); self.log('ERROR template: '+str(e))
    def canvas_settings(self):
        try:
            w,h,m,g,s=self.settings(); messagebox.showinfo('Canvas',f'Width: {w} cm\nLength: {h} cm\nMargin: {m} cm\nPiece gap: {g} cm\nSearch step: {s} cm'); self.log('Canvas values applied.')
        except Exception as e: messagebox.showerror('Canvas settings',str(e))
    def import_excel(self):
        path=filedialog.askopenfilename(filetypes=[('Excel workbook','*.xlsx *.xlsm'),('CSV','*.csv')])
        if not path:return
        try:
            rows=[]
            if path.lower().endswith('.csv'):
                with open(path,newline='',encoding='utf-8-sig') as f: rows=list(csv.DictReader(f))
            else:
                from openpyxl import load_workbook
                wb=load_workbook(path,data_only=True,read_only=True); ws=wb.active
                headers=[str(c).strip().lower() if c is not None else '' for c in next(ws.iter_rows(values_only=True))]
                for values in ws.iter_rows(min_row=2,values_only=True):
                    rows.append({headers[i]:values[i] for i in range(min(len(headers),len(values)))})
                wb.close()
            parsed=[]
            for r in rows:
                size=str(r.get('size') or r.get('ukuran') or '').strip()
                qty=r.get('qty') or r.get('quantity') or r.get('jumlah') or 1
                if size: parsed.append({'size':size,'qty':int(qty),'name':r.get('nama') or r.get('name') or '', 'number':r.get('nomor') or r.get('number') or ''})
            if not parsed: raise ValueError('Kolom minimal Size dan Qty/Jumlah diperlukan.')
            self.order_data=parsed; self.update_data_summary(); self.log(f'Imported order rows: {len(parsed)} from {os.path.basename(path)}')
        except Exception as e: messagebox.showerror('Import Excel',str(e)); self.log('ERROR Excel: '+str(e))
    def input_qty(self):
        win=tk.Toplevel(self); win.title('Input jumlah per size'); win.configure(bg=PANEL); win.resizable(False,False)
        tk.Label(win,text='Input quantity per size (contoh: S=10, M=20, L=15)',bg=PANEL,fg=FG).pack(padx=14,pady=12)
        ent=tk.Entry(win,width=48); ent.insert(0,'S=10, M=20, L=15, XL=10'); ent.pack(padx=14,pady=6)
        def apply():
            try:
                rows=[]
                for item in ent.get().split(','):
                    size,qty=item.strip().split('='); rows.append({'size':size.strip(),'qty':int(qty),'name':'','number':''})
                if any(x['qty']<1 for x in rows): raise ValueError('Qty harus minimal 1.')
                self.order_data=rows; self.update_data_summary(); self.log('Manual size quantity set.'); win.destroy()
            except Exception as e: messagebox.showerror('Input quantity',str(e),parent=win)
        tk.Button(win,text='APPLY',command=apply,bg=GOLD,fg='#171717').pack(pady=12)
    def update_data_summary(self):
        self.data_summary.set(' • '.join(f'{r["size"]}: {r["qty"]}' for r in self.order_data)); self.summary.set(f'Template: {len(self.template)} contour(s) | Order rows: {len(self.order_data)}')
    def generate(self):
        if not self.template: messagebox.showwarning('Template missing','Select pattern shapes in CorelDRAW and click SET TEMPLATE.'); return
        if not self.order_data: messagebox.showwarning('Order missing','Import Excel or input quantity per size first.'); return
        try:
            w,h,m,g,s=self.settings()
            pieces=[]
            for row in self.order_data:
                # MVP: each set/order quantity expands each captured template contour.
                for contour in self.template:
                    pieces.append(Piece(f'{contour["name"]} {row["size"]}',contour.get('kind','panel'),contour['points'],int(row['qty']),bool(contour.get('allow_180',True))))
            self.placements=RaglanNestingEngine(w,h,m,g,s).nest(pieces)
            self.summary.set(f'{len(self.placements)} placements | generated from template and order quantity')
            self.draw(); self.log(f'Nesting completed: {len(self.placements)} placed.')
        except Exception as e: messagebox.showerror('Generate nesting',str(e)); self.log('ERROR nesting: '+str(e))
    def draw(self):
        self.canvas.delete('all'); cw=max(self.canvas.winfo_width(),500); ch=max(self.canvas.winfo_height(),400)
        try:w,h,_,_,_=self.settings()
        except:w,h=150,250
        scale=min((cw-50)/w,(ch-50)/h); ox=(cw-w*scale)/2; oy=(ch-h*scale)/2
        self.canvas.create_rectangle(ox,oy,ox+w*scale,oy+h*scale,outline=GOLD,width=2)
        for p in self.placements:
            pts=[(ox+x*scale,oy+(h-y)*scale) for x,y in p.points]; flat=[v for xy in pts for v in xy]
            self.canvas.create_polygon(*flat,outline=GOLD,fill='#30343A',width=1.1)
            if pts:self.canvas.create_text(sum(x for x,y in pts)/len(pts),sum(y for x,y in pts)/len(pts),text=p.name,fill=FG,font=('Segoe UI',7))
    def auto_layout(self):
        if not self.placements:self.generate()
        if not self.placements:return
        try:
            path=os.path.join(tempfile.gettempdir(),'jersey_auto_tool_layout.svg')
            w,h,_,_,_=self.settings(); self.corel.generate_svg(self.placements,w,h,path); self.corel.import_svg(path)
            self.status.set('COREL: CONNECTED | LAYOUT IMPORTED'); self.log('Auto layout SVG imported into CorelDRAW.')
            messagebox.showinfo('Auto Layout','Layout vector telah dikirim ke CorelDRAW.')
        except Exception as e: messagebox.showerror('Auto Layout',str(e)); self.log('ERROR Corel layout: '+str(e))
if __name__=='__main__': JerseyAutoTool().mainloop()
