import tkinter as tk
from tkinter import ttk, messagebox
from agent import Agent

class App:
    def __init__(self,root):
        self.root=root; self.root.title("Gensses AI — Research + Coding Agent"); self.root.geometry("1200x800")
        self.agent=Agent(); self.build()

    def build(self):
        top=ttk.Frame(self.root,padding=10); top.pack(fill="x")
        ttk.Label(top,text="Gensses AI",font=("Segoe UI",20,"bold")).pack(side="left")
        self.status=ttk.Label(top,text="Checking Ollama..."); self.status.pack(side="right")
        opts=ttk.Frame(self.root,padding=(10,0,10,5)); opts.pack(fill="x")
        self.edit=tk.BooleanVar(value=self.agent.allow_edit); self.auto=tk.BooleanVar(value=self.agent.auto_apply); self.learnvar=tk.BooleanVar(value=self.agent.auto_learn)
        ttk.Checkbutton(opts,text="Allow AI to edit project",variable=self.edit,command=self.sync).pack(side="left")
        ttk.Checkbutton(opts,text="Auto Apply Edits",variable=self.auto,command=self.sync).pack(side="left",padx=15)
        ttk.Checkbutton(opts,text="Auto Learn + Google Search",variable=self.learnvar,command=self.sync).pack(side="left")
        self.chat=tk.Text(self.root,wrap="word",state="disabled",font=("Segoe UI",11)); self.chat.pack(fill="both",expand=True,padx=10,pady=10)
        bottom=ttk.Frame(self.root,padding=10); bottom.pack(fill="x")
        self.input=tk.Text(bottom,height=4,font=("Segoe UI",11)); self.input.pack(side="left",fill="both",expand=True); self.input.bind("<Control-Return>",lambda e:self.send())
        ttk.Button(bottom,text="Send",command=self.send).pack(side="left",padx=6)
        ttk.Button(bottom,text="Learn Now",command=self.learn).pack(side="left",padx=6)
        ttk.Button(bottom,text="Memory",command=self.memory).pack(side="left",padx=6)
        ttk.Button(bottom,text="Refresh",command=self.refresh).pack(side="left",padx=6)
        self.refresh(); self.load_chat()

    def sync(self):
        self.agent.set_permissions(self.edit.get(),self.auto.get(),self.learnvar.get())

    def add(self,who,text):
        self.chat.config(state="normal"); self.chat.insert("end",f"{who}: {text}\n\n"); self.chat.see("end"); self.chat.config(state="disabled")

    def load_chat(self):
        for m in self.agent.db.messages(): self.add("You" if m["role"]=="user" else "Assistant",m["content"])

    def send(self):
        q=self.input.get("1.0","end").strip()
        if not q:return
        self.input.delete("1.0","end"); self.add("You",q); self.status.config(text="Researching / thinking..."); self.root.update_idletasks()
        a=self.agent.ask(q); self.add("Assistant",a); self.status.config(text="Ready")

    def learn(self):
        q=self.input.get("1.0","end").strip()
        if not q:return
        self.input.delete("1.0","end"); self.add("You",q); self.status.config(text="Learning from Google...")
        a=self.agent.learn(q); self.add("System",a); self.status.config(text="Ready")

    def memory(self):
        ms=self.agent.db.memories(); text="\n".join("- "+m["content"] for m in ms) or "Memory is empty."
        messagebox.showinfo("Shared Database Memory",text)

    def refresh(self):
        self.status.config(text="Ollama: connected" if self.agent.ollama.available() else "Ollama: not running")

if __name__=="__main__":
    root=tk.Tk(); App(root); root.mainloop()
