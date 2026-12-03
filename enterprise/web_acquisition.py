"""Bounded, operator-approved public HTML acquisition; no arbitrary URL input."""
import hashlib,http.client,ipaddress,socket,ssl,time
from html.parser import HTMLParser
from urllib.parse import urlsplit
from urllib.robotparser import RobotFileParser
HOST="www.alfardan.com.qa"
PATHS=("/business","/en/automotive","/hospitality")
AGENT="AlfardanKnowledgeResearch/1.0"
MAX_BYTES=2*1024*1024

def public_ip(host):
    # Resolve once, reject non-global answers, then connect to the selected IP.
    ips={x[4][0] for x in socket.getaddrinfo(host,443,type=socket.SOCK_STREAM)}
    if not ips or any(not ipaddress.ip_address(x).is_global for x in ips):
        raise ValueError("Unsafe DNS destination")
    return sorted(ips)[0]

class PinnedHTTPS(http.client.HTTPSConnection):
    """Pin transport address while preserving TLS hostname verification."""
    def connect(self):
        raw=socket.create_connection((public_ip(self.host),443),self.timeout)
        try: self.sock=self._context.wrap_socket(raw,server_hostname=self.host)
        except Exception:
            raw.close()
            raise

def fetch(path,kind):
    # Fixed allowlist; no redirects, proxies, credentials or cookies.
    if path not in (*PATHS,"/robots.txt"): raise ValueError("Unapproved path")
    conn=PinnedHTTPS(HOST,timeout=10,context=ssl.create_default_context())
    try:
        conn.request("GET",path,headers={"User-Agent":AGENT,"Accept":kind,"Accept-Encoding":"identity"})
        res=conn.getresponse()
        if res.status!=200: raise ValueError("Source did not return HTTP 200")
        if res.getheader("Content-Type","").split(";")[0].strip().lower()!=kind: raise ValueError("Unexpected media type")
        raw=res.read(MAX_BYTES+1)
        if not raw or len(raw)>MAX_BYTES: raise ValueError("Response size rejected")
        return raw
    finally: conn.close()

class TextExtractor(HTMLParser):
    """Extract inert text only; skip scripts, styles and navigation."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.skip=0
        self.parts=[]
    def handle_starttag(self,tag,attrs):
        if tag in ("script","style","noscript","nav","footer","svg"): self.skip+=1
    def handle_endtag(self,tag):
        if tag in ("script","style","noscript","nav","footer","svg"): self.skip=max(0,self.skip-1)
    def handle_data(self,data):
        if not self.skip and data.strip(): self.parts.append(" ".join(data.split()))

def extract(raw):
    parser=TextExtractor()
    parser.feed(raw.decode("utf-8",errors="replace"))
    text="\n".join(parser.parts)
    if len(text)<100: raise ValueError("Insufficient extracted text")
    return text[:200000]

def acquire():
    # Fail closed if robots policy cannot be retrieved or interpreted.
    robots=RobotFileParser()
    robots.parse(fetch("/robots.txt","text/plain").decode("utf-8").splitlines())
    for path in PATHS:
        url="https://"+HOST+path
        if not robots.can_fetch(AGENT,url): continue
        time.sleep(max(2,robots.crawl_delay(AGENT) or 0))
        raw=fetch(path,"text/html")
        yield url,hashlib.sha256(raw).hexdigest(),raw,extract(raw)
