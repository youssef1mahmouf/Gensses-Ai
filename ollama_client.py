import json, urllib.request
from config import OLLAMA_URL, MODEL

class OllamaClient:
    def available(self):
        try:
            req=urllib.request.Request(OLLAMA_URL+"/api/tags",method="GET")
            with urllib.request.urlopen(req,timeout=2) as r: return r.status==200
        except Exception: return False

    def chat(self, messages, model=None):
        payload=json.dumps({"model":model or MODEL,"messages":messages,"stream":False}).encode()
        req=urllib.request.Request(OLLAMA_URL+"/api/chat",data=payload,
                                   headers={"Content-Type":"application/json"},method="POST")
        with urllib.request.urlopen(req,timeout=180) as r:
            data=json.loads(r.read().decode("utf-8"))
        return data.get("message",{}).get("content","No response returned.")
