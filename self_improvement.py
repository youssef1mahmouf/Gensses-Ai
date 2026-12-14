import os,json,shutil,difflib,subprocess,sys
from datetime import datetime

class SelfImprovement:
    """Safe local implementation layer: apply multi-file changes, run tests, and report errors."""
    def __init__(self, root="."):
        self.root=os.path.abspath(root)
        self.backups=os.path.join(self.root,"backups")
        self.proposals=os.path.join(self.root,"proposals")
        self.log=os.path.join(self.root,"change_log.json")
        os.makedirs(self.backups,exist_ok=True); os.makedirs(self.proposals,exist_ok=True)
        if not os.path.exists(self.log): self._save(self.log,[])

    def _save(self,p,data):
        with open(p,"w",encoding="utf-8") as f: json.dump(data,f,ensure_ascii=False,indent=2)

    def _safe(self,rel):
        n=os.path.normpath(rel)
        return bool(n) and not os.path.isabs(n) and n!=".." and not n.startswith(".."+os.sep)

    def apply_changes(self, changes, title="AI code edit"):
        if not changes: return True,"No changes."
        for c in changes:
            if not self._safe(c.get("file","")): return False,"Unsafe path blocked."
            if "content" not in c: return False,f"Missing content for {c.get('file')}."
        backup=datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        bdir=os.path.join(self.backups,backup); os.makedirs(bdir,exist_ok=True)
        diffs=[]
        for c in changes:
            rel=c["file"]; target=os.path.join(self.root,rel)
            if os.path.isfile(target):
                dst=os.path.join(bdir,rel); os.makedirs(os.path.dirname(dst),exist_ok=True)
                shutil.copy2(target,dst)
            old=open(target,encoding="utf-8").read() if os.path.exists(target) else ""
            new=c["content"]
            os.makedirs(os.path.dirname(target) or self.root,exist_ok=True)
            with open(target,"w",encoding="utf-8") as f:f.write(new)
            diffs.append({"file":rel,"diff":"".join(difflib.unified_diff(old.splitlines(True),new.splitlines(True)))})
        log=json.load(open(self.log,encoding="utf-8"))
        log.append({"title":title,"backup":backup,"time":datetime.now().isoformat(timespec="seconds"),
                    "files":[c["file"] for c in changes],"diffs":diffs})
        self._save(self.log,log)
        return True,f"Applied {len(changes)} file change(s). Backup: {backup}"

    def run_check(self, command=None, timeout=60):
        """Run a project validation command. No shell=True; only common development commands."""
        if command is None:
            if os.path.exists(os.path.join(self.root,"requirements.txt")): command=[sys.executable,"-m","compileall","-q","."]
            elif os.path.exists(os.path.join(self.root,"package.json")): command=["npm","test","--","--runInBand"]
            else: command=[sys.executable,"-m","compileall","-q","."]
        if isinstance(command,str):
            import shlex; command=shlex.split(command)
        allowed={"python","python3","pytest","npm","node","dart","flutter","git"}
        exe=os.path.basename(command[0]).lower()
        if exe not in allowed and command[0] != sys.executable:
            return False,"Command blocked by safety policy."
        try:
            p=subprocess.run(command,cwd=self.root,capture_output=True,text=True,timeout=timeout)
            out=(p.stdout+"\n"+p.stderr).strip()
            return p.returncode==0,out[-12000:]
        except Exception as e: return False,str(e)
