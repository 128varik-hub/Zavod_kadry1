from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import socket
import sys
import webbrowser

def local_addresses():
    return sorted({ip for ip in socket.gethostbyname_ex(socket.gethostname())[2]
                   if not ip.startswith(('127.', '169.254.'))})

def main():
    directory = Path(__file__).resolve().parent / 'mobile' / 'dist'
    handler = partial(SimpleHTTPRequestHandler, directory=str(directory))
    lan = '--phone' in sys.argv
    host = '0.0.0.0' if lan else '127.0.0.1'
    with ThreadingHTTPServer((host, 8766), handler) as server:
        url = 'http://127.0.0.1:8766/'
        print('Laptop:', url, flush=True)
        if lan:
            for address in local_addresses():
                print('Phone: http://' + address + ':8766/', flush=True)
            print('Wi-Fi IPv4: ipconfig', flush=True)
        print('Stop: Ctrl+C', flush=True)
        if '--no-open' not in sys.argv:
            webbrowser.open(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass

if __name__ == '__main__':
    main()
