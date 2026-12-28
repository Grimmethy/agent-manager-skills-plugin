import http.server,sys
OUT=sys.argv[1]
class H(http.server.BaseHTTPRequestHandler):
    def do_POST(self):
        n=int(self.headers.get('content-length',0)); data=self.rfile.read(n)
        open(OUT,'wb').write(data)
        self.send_response(204); self.send_header('Access-Control-Allow-Origin','*'); self.end_headers()
        print('got',n,flush=True)
        import threading; threading.Thread(target=self.server.shutdown).start()
    def do_OPTIONS(self):
        self.send_response(204)
        for k,v in [('Access-Control-Allow-Origin','*'),('Access-Control-Allow-Methods','POST'),('Access-Control-Allow-Headers','*'),('Access-Control-Allow-Private-Network','true')]: self.send_header(k,v)
        self.end_headers()
    def log_message(self,*a): pass
http.server.HTTPServer(('127.0.0.1',7791),H).serve_forever()
