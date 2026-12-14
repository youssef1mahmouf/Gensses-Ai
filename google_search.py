import re, json, urllib.parse, urllib.request, urllib.error
from html import unescape
from config import GOOGLE_API_KEY, GOOGLE_CX, MAX_SEARCH_RESULTS, MAX_PAGE_CHARS

class GoogleSearch:
    def __init__(self, db):
        self.db=db

    def _clean(self, html):
        html=re.sub(r"<script[\s\S]*?</script>", " ", html, flags=re.I)
        html=re.sub(r"<style[\s\S]*?</style>", " ", html, flags=re.I)
        html=re.sub(r"<[^>]+>", " ", html)
        html=unescape(html)
        return re.sub(r"\s+"," ",html).strip()

    def _api_search(self, query):
        url="https://www.googleapis.com/customsearch/v1?"+urllib.parse.urlencode({
            "key":GOOGLE_API_KEY,"cx":GOOGLE_CX,"q":query,"num":MAX_SEARCH_RESULTS})
        req=urllib.request.Request(url,headers={"User-Agent":"GenssesAI/1.0"})
        with urllib.request.urlopen(req,timeout=15) as r:
            data=json.loads(r.read().decode("utf-8"))
        return [{"title":x.get("title",""),"url":x.get("link",""),"snippet":x.get("snippet","")}
                for x in data.get("items",[])]

    def _public_google(self, query):
        # No API key is required. Google may change this HTML at any time;
        # if it blocks automated requests, configure the Custom Search API above.
        url="https://www.google.com/search?"+urllib.parse.urlencode({
            "q":query,"num":MAX_SEARCH_RESULTS,"hl":"en"})
        req=urllib.request.Request(url,headers={
            "User-Agent":"Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36"})
        with urllib.request.urlopen(req,timeout=15) as r:
            html=r.read().decode("utf-8","ignore")
        results=[]
        # Google result blocks generally contain <a href="/url?q=..."> or direct links.
        for m in re.finditer(r'<a href="([^"]+)"[^>]*>(.*?)</a>',html,re.I|re.S):
            href=unescape(m.group(1))
            title=self._clean(m.group(2))
            if href.startswith("/url?q="):
                href=urllib.parse.parse_qs(urllib.parse.urlparse(href).query).get("q",[""])[0]
            if href.startswith("http") and "google." not in urllib.parse.urlparse(href).netloc and len(title)>3:
                if not any(x["url"]==href for x in results):
                    results.append({"title":title[:300],"url":href,"snippet":""})
            if len(results)>=MAX_SEARCH_RESULTS: break
        return results

    def search(self, query):
        if GOOGLE_API_KEY and GOOGLE_CX:
            try: return self._api_search(query)
            except Exception: pass
        return self._public_google(query)

    def learn(self, query):
        results=self.search(query)
        saved=0
        for r in results:
            content=""
            try:
                req=urllib.request.Request(r["url"],headers={"User-Agent":"Mozilla/5.0"})
                with urllib.request.urlopen(req,timeout=10) as resp:
                    raw=resp.read(MAX_PAGE_CHARS*2).decode("utf-8","ignore")
                content=self._clean(raw)[:MAX_PAGE_CHARS]
            except Exception:
                content=r.get("snippet","")
            self.db.add_knowledge(r.get("title",""),r.get("url",""),r.get("snippet",""),content,query)
            saved+=1
        self.db.add_learning_run(query,"completed",saved)
        return results, saved
