
import os, sys, tkinter as tk
from tkinter import ttk, messagebox, simpledialog, filedialog
from core import Core

BASE=os.path.dirname(os.path.abspath(__file__))
EXE=os.path.join(BASE,"..","cpp","build","text_editor_core.exe" if os.name=="nt" else "text_editor_core")
class EditorApp:
    def __init__(self, root):
        self.root=root; self.root.title("Mini Text Editor & Scientific Calculator"); self.root.geometry("1050x720")
        self.core=Core(EXE); self._updating=False; self.last_synced=""
        self._sync_job=None
        self._build()
        self.core.set_text(""); self.last_synced=""
        self.root.protocol("WM_DELETE_WINDOW", self.close)
    def _build(self):
        bar=ttk.Frame(self.root,padding=8);bar.pack(fill="x")
        for label,cmd in [("Undo",self.undo),("Redo",self.redo),("Find / Replace",self.find_replace),("Check Brackets",self.check_brackets),("Open",self.open_file),("Save",self.save_file)]:
            ttk.Button(bar,text=label,command=cmd).pack(side="left",padx=3)
        panes=ttk.Panedwindow(self.root,orient="horizontal");panes.pack(fill="both",expand=True,padx=8,pady=5)
        left=ttk.Frame(panes);right=ttk.Frame(panes);panes.add(left,weight=3);panes.add(right,weight=2)
        ttk.Label(left,text="Text editor").pack(anchor="w")
        self.text=tk.Text(left,wrap="word",undo=False,font=("Consolas",12));self.text.pack(fill="both",expand=True)
        # Debounce synchronization so UniKey/IME can finish composing a character
        # before the C++ core records the edit as one history operation.
        self.text.bind("<KeyRelease>",self.schedule_sync)
        self.text.bind("<<Paste>>",self.schedule_sync)
        self.text.bind("<<Cut>>",self.schedule_sync)
        ttk.Label(right,text="Scientific expression calculator").pack(anchor="w")
        self.expr=tk.StringVar(value="sin(0.5) + 2^3")
        ttk.Entry(right,textvariable=self.expr,font=("Consolas",13)).pack(fill="x",pady=6)
        ttk.Label(right,text="Variables (optional, e.g. x=2;y=3)").pack(anchor="w")
        self.variables=tk.StringVar(value="x=2")
        ttk.Entry(right,textvariable=self.variables,font=("Consolas",11)).pack(fill="x",pady=3)
        ttk.Button(right,text="Calculate",command=self.calculate).pack(anchor="w")
        self.result=tk.StringVar(value="Result will appear here")
        ttk.Label(right,textvariable=self.result,wraplength=360).pack(anchor="w",pady=8)
        ttk.Label(right,text="Postfix expression").pack(anchor="w",pady=(15,0))
        self.post=tk.StringVar()
        ttk.Label(right,textvariable=self.post,wraplength=360).pack(anchor="w")
        ttk.Label(right,text="Expression tree").pack(anchor="w",pady=(12,2))
        self.tree_canvas=tk.Canvas(right,height=210,background="white",highlightthickness=1,highlightbackground="#cccccc")
        self.tree_canvas.pack(fill="x",expand=False)
        ttk.Label(right,text="Variables can be supplied through the C++ core interface. Trigonometric functions use radians.").pack(anchor="w",pady=8)
        ttk.Label(right,text="Shortcuts: Ctrl+Z Undo | Ctrl+Y Redo").pack(anchor="w",pady=8)
        self.text.bind("<Control-z>",lambda e:(self.undo(),"break"))
        self.text.bind("<Control-y>",lambda e:(self.redo(),"break"))
    def schedule_sync(self,event=None):
        """Wait briefly after typing so UniKey's composition is committed first."""
        if self._updating:
            return
        if self._sync_job is not None:
            self.root.after_cancel(self._sync_job)
        self._sync_job=self.root.after(450,self._run_scheduled_sync)

    def _run_scheduled_sync(self):
        self._sync_job=None
        self.sync_text()

    def flush_sync(self):
        """Commit pending UI text before commands such as Undo/Redo or file actions."""
        if self._sync_job is not None:
            self.root.after_cancel(self._sync_job)
            self._sync_job=None
        self.sync_text()

    def sync_text(self,event=None):
        if self._updating:return
        value=self.text.get("1.0","end-1c")
        try:
            old=self.last_synced
            prefix=0
            while prefix < min(len(old),len(value)) and old[prefix]==value[prefix]: prefix+=1
            suffix=0
            while suffix < min(len(old)-prefix,len(value)-prefix) and old[len(old)-1-suffix]==value[len(value)-1-suffix]: suffix+=1
            old_end=len(old)-suffix if suffix else len(old)
            new_end=len(value)-suffix if suffix else len(value)
            # Tk/Python indexes Unicode characters; C++ std::string indexes UTF-8 bytes.
            byte_position=len(old[:prefix].encode("utf-8"))
            byte_removed=len(old[prefix:old_end].encode("utf-8"))
            inserted=value[prefix:new_end]
            if byte_removed or inserted:
                # A single EDIT command makes replacement atomic for Undo/Redo.
                self.core.edit(byte_position,byte_removed,inserted)
            self.last_synced=value
        except Exception as e: messagebox.showerror("Core error",str(e))
    def refresh(self):
        self._updating=True
        value=self.core.get_text()
        self.text.delete("1.0","end");self.text.insert("1.0",value)
        self.last_synced=value
        self._updating=False
    def undo(self):
        self.flush_sync();self.core.undo();self.refresh()
    def redo(self):
        self.flush_sync();self.core.redo();self.refresh()
    def find_replace(self):
        self.flush_sync()
        old=simpledialog.askstring("Find & Replace","Find:")
        if old is None:return
        new=simpledialog.askstring("Find & Replace","Replace with:")
        if new is None:return
        count=self.core.replace(old,new);self.refresh()
        messagebox.showinfo("Find & Replace",f"Replaced {count} occurrence(s).")
    def check_brackets(self):
        ok,msg=self.core.brackets(self.text.get("1.0","end-1c"))
        messagebox.showinfo("Bracket matching",msg)
    def calculate(self):
        try:
            expression=self.expr.get()
            variables={}
            raw=self.variables.get().strip()
            if raw:
                for item in raw.split(";"):
                    if "=" not in item: raise ValueError("Variables must use name=value;name=value")
                    name,value=item.split("=",1)
                    name=name.strip()
                    if not name.isidentifier(): raise ValueError(f"Invalid variable name: {name}")
                    variables[name]=float(value.strip())
            result=self.core.calc(expression,variables)
            self.result.set(f"Result: {result:.12g}")
            postfix=self.core.postfix(expression)
            self.post.set("Postfix: "+postfix)
            self.draw_expression_tree(postfix)
        except Exception as e:self.result.set("Error: "+str(e))
    def draw_expression_tree(self, postfix):
        self.tree_canvas.delete("all")
        stack=[]
        binary={"+","-","*","/","^"}
        unary={"u-","sin","cos","tan","log","sqrt","abs"}
        for token in postfix.split():
            node={"value":token,"left":None,"right":None}
            if token in binary:
                if len(stack)<2: return
                node["right"]=stack.pop();node["left"]=stack.pop()
            elif token in unary:
                if not stack:return
                node["left"]=stack.pop()
            stack.append(node)
        if not stack:return
        tree=stack[-1]
        def height(n): return 0 if n is None else 1+max(height(n["left"]),height(n["right"]))
        levels=height(tree); width=max(320,self.tree_canvas.winfo_width())
        def draw(n,x,y,dx):
            if n is None:return
            r=17
            for child,cx in ((n["left"],x-dx),(n["right"],x+dx)):
                if child:
                    self.tree_canvas.create_line(x,y+4,cx,y+48-4,fill="#667788",width=1.5)
                    draw(child,cx,y+48,dx/2)
            self.tree_canvas.create_oval(x-r,y-r,x+r,y+r,fill="#e7effa",outline="#456")
            self.tree_canvas.create_text(x,y,text=n["value"],font=("Arial",9))
        draw(tree,width/2,25,max(35,width/(2**min(levels,4))))
    def open_file(self):
        path=filedialog.askopenfilename()
        if not path:return
        self.flush_sync()
        with open(path,"r",encoding="utf-8") as f:
            value=f.read()
        self.core.set_text(value)
        self.refresh()
    def save_file(self):
        path=filedialog.asksaveasfilename(defaultextension=".txt")
        if not path:return
        with open(path,"w",encoding="utf-8") as f:f.write(self.text.get("1.0","end-1c"))
    def close(self):
        self.core.close();self.root.destroy()
if __name__=="__main__":
    r=tk.Tk();EditorApp(r);r.mainloop()
