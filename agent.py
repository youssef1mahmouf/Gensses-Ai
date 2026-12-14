import re, json, os
from db import Database
from ollama_client import OllamaClient
from google_search import GoogleSearch
from self_improvement import SelfImprovement
from config import DB_FILE, AUTO_LEARN, AUTO_SEARCH_FOR_UNKNOWN, ALLOW_PROJECT_EDIT, AUTO_APPLY_EDITS

class Agent:
    def __init__(self):
        self.db=Database(DB_FILE); self.ollama=OllamaClient()
        self.searcher=GoogleSearch(self.db); self.improver=SelfImprovement()
        self.allow_edit=ALLOW_PROJECT_EDIT; self.auto_apply=AUTO_APPLY_EDITS; self.auto_learn=AUTO_LEARN

    def _tokens(self,s): return re.findall(r"[A-Za-z0-9_\u0600-\u06FF]{3,}",s.lower())

    def _needs_learning(self,text):
        keys=["تعلم","اتعلم","ابحث","بحث","learn","research","study","find out","دور على","اعرف كل","اجمع معلومات"]
        return any(k in text.lower() for k in keys)

    def _needs_build(self,text):
        keys=["ضيف","أضف","اضف","اعمل","أنشئ","انشئ","طور","طوّر","تطوير","feature","build","implement",
              "add","create","develop","improve","upgrade","modify","عدّل","عدل","خاصية","ميزة"]
        return any(k in text.lower() for k in keys)

    def _query_from_learning(self,text):
        return re.sub(r"(?i)\b(تعلم|اتعلم|ابحث|بحث|learn|research|study|find out|دور على|اعرف كل|اجمع معلومات)\b"," ",text).strip(" :،")

    def _project_context(self):
        chunks=[]
        for root,dirs,files in os.walk("."):
            dirs[:]=[d for d in dirs if d not in {".git","__pycache__","backups","proposals","node_modules",".venv","venv"}]
            for fn in files:
                if fn.endswith((".py",".js",".ts",".tsx",".jsx",".html",".css",".json",".dart",".md",".yaml",".yml",".sql")):
                    p=os.path.join(root,fn)
                    try:
                        text=open(p,encoding="utf-8").read()
                        chunks.append(f"FILE: {p}\n{text[:16000]}")
                    except: pass
        return "\n\n".join(chunks[:60])

    def _system(self,knowledge,project,build_mode=False):
        extra = """
DEVELOPMENT MODE:
- The user may ask you to add, develop, improve, or change a feature.
- Treat that as an implementation task, not merely an explanation.
- Inspect the existing project and preserve existing functionality.
- You may create new files and modify multiple existing files.
- Return COMPLETE file contents for every changed/created file.
- Prefer the smallest coherent architecture change; do not rewrite unrelated files.
- If a feature needs dependencies, include the exact dependency-file change.
""" if build_mode else ""
        return """You are Gensses AI, a persistent local research + autonomous coding agent.
Use the ENTIRE conversation context, saved knowledge, and the supplied project files.
Never claim a change was applied unless the application reports it.
When editing is enabled, return JSON ONLY:
{"answer":"...","changes":[{"file":"relative/path","content":"complete file content"}],"check_command":"optional validation command"}
If no code change is needed, changes=[].
Do not put markdown fences around JSON.
""" + extra

    def _call_model(self,text,history,knowledge,memories,project,build_mode):
        system=self._system(knowledge,project,build_mode)
        if memories: system+="\nSaved memory:\n"+memories
        if knowledge: system+="\nRelevant learned knowledge:\n"+knowledge
        if project: system+="\nPROJECT FILES:\n"+project
        msgs=[{"role":"system","content":system}]
        msgs += [{"role":m["role"],"content":m["content"]} for m in history[-120:]]
        return self.ollama.chat(msgs)

    def ask(self,text):
        self.db.add_message("user",text)
        notice=""
        if self.auto_learn and self._needs_learning(text):
            q=self._query_from_learning(text) or text
            try:
                _,saved=self.searcher.learn(q); self.db.add_memory(f"Learning topic: {q}", "google")
                notice=f"Google learning: {saved} source(s) saved to gensses.db."
            except Exception as e: notice=f"Google learning failed: {e}"

        history=self.db.messages()
        knowledge="\n".join(f"[{x['title']}] {x['url']}\n{x['content'][:5000]}" for x in self.db.search_knowledge(self._tokens(text),10))
        memories="\n".join(x["content"] for x in self.db.memories()[-50:])
        project=self._project_context() if self.allow_edit else ""
        build_mode=self._needs_build(text)

        try:
            raw=self._call_model(text,history,knowledge,memories,project,build_mode)
            answer=raw; changes=[]; check=None
            if self.allow_edit:
                try:
                    obj=json.loads(raw); answer=obj.get("answer",raw); changes=obj.get("changes",[]); check=obj.get("check_command")
                except json.JSONDecodeError:
                    obj=None

                if changes and self.auto_apply:
                    ok,msg=self.improver.apply_changes(changes,"Gensses AI feature implementation")
                    answer += "\n\n[Code Agent] "+msg
                    # Validate after implementation. The model can request a project-specific check.
                    if ok:
                        passed,out=self.improver.run_check(check)
                        answer += "\n[Validation] "+("PASSED" if passed else "FAILED")+"\n"+out
                        # Give the model one repair pass using the actual error.
                        if not passed:
                            repair_prompt=(text+"\n\nThe previous implementation was applied but validation failed. "
                                           "Repair the implementation. Validation output:\n"+out)
                            self.db.add_message("assistant",answer)
                            history=self.db.messages()
                            repair_raw=self._call_model(repair_prompt,history,knowledge,memories,self._project_context(),True)
                            try:
                                robj=json.loads(repair_raw); rchanges=robj.get("changes",[])
                                if rchanges:
                                    rok,rmsg=self.improver.apply_changes(rchanges,"Gensses AI automatic repair")
                                    answer += "\n[Auto Repair] "+rmsg
                                    if rok:
                                        p2,o2=self.improver.run_check(robj.get("check_command") or check)
                                        answer += "\n[Re-validation] "+("PASSED" if p2 else "FAILED")+"\n"+o2
                            except json.JSONDecodeError: pass
                elif changes:
                    answer += "\n\n[Code Agent] Changes generated but not applied. Enable Auto Apply Edits."
            if notice: answer=notice+"\n\n"+answer
        except Exception as e:
            answer=f"Ollama connection error: {e}"
            if notice: answer=notice+"\n"+answer
        self.db.add_message("assistant",answer)
        return answer

    def learn(self,text):
        q=self._query_from_learning(text) or text
        try:
            _,saved=self.searcher.learn(q); self.db.add_memory(f"Learning topic: {q}", "google")
            return f"Learned and stored {saved} Google source(s) in gensses.db."
        except Exception as e: return f"Learning error: {e}"

    def set_permissions(self,edit=None,auto_apply=None,auto_learn=None):
        if edit is not None:self.allow_edit=edit
        if auto_apply is not None:self.auto_apply=auto_apply
        if auto_learn is not None:self.auto_learn=auto_learn
