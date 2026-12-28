# Local receiver that keeps running: POST /<filename> writes <outdir>/<filename>. Stop it by its pid when done.
import http.server,sys,os,re
OUT=sys.argv[1]
class H(http.server.BaseHTTPRequestHandler):
    def setup(self):
        super().setup(); self.connection.settimeout(60)
    def do_POST(self):
        name=re.sub(r'[^A-Za-z0-9_.\-]','',os.path.basename(self.path))[:120] or 'unnamed.md'
        n=int(self.headers.get('content-length',0)); data=self.rfile.read(n)
        open(os.path.join(OUT,name),'wb').write(data)
        self.send_response(204); self.send_header('Access-Control-Allow-Origin','*'); self.end_headers()
        print('got',name,n,flush=True)
    def do_OPTIONS(self):
        self.send_response(204)
        for k,v in [('Access-Control-Allow-Origin','*'),('Access-Control-Allow-Methods','POST'),('Access-Control-Allow-Headers','*'),('Access-Control-Allow-Private-Network','true')]: self.send_header(k,v)
        self.end_headers()
    def log_message(self,*a): pass
H.timeout=60
class S(http.server.ThreadingHTTPServer):
    daemon_threads=True
S(('127.0.0.1',7791),H).serve_forever()
