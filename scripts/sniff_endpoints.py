"""
Attach to a running UmamusumePrettyDerby.exe and log every API endpoint.

Usage:
  1. Open the game normally and get to the main menu
  2. Run: python scripts/sniff_endpoints.py
  3. In the game, start a training run (MANT / scenario 4)
  4. Watch the console for endpoint logs
  5. Press Ctrl+C to stop
"""
import frida
import sys
import time

PROCESS_NAME = "UmamusumePrettyDerby.exe"

# Uses the exact same TLS hook logic as main.py
JS_CODE = r'''
'use strict';
(function() {
    var buffers = {};
    var attached = {};
    function parseHttp(text) {
        if (text.indexOf('/umamusume/') < 0) return;
        var em = text.match(/POST\s+\/umamusume\/([^\s]+)\s+HTTP/i);
        if (!em) return;
        var appVer = text.match(/(?:^|\r\n)APP-VER:\s*([^\r\n]+)/i);
        var resVer = text.match(/(?:^|\r\n)RES-VER:\s*([^\r\n]+)/i);
        var device = text.match(/(?:^|\r\n)Device:\s*([^\r\n]+)/i);
        var contentLen = text.match(/Content-Length:\s*(\d+)/i);
        send({
            type: 'endpoint',
            endpoint: em[1],
            app_ver: appVer ? appVer[1].trim() : '',
            res_ver: resVer ? resVer[1].trim() : '',
            device: device ? device[1].trim() : '',
            content_length: contentLen ? parseInt(contentLen[1]) : 0
        });
    }
    function parseChunk(key, chunk) {
        var buf = (buffers[key] || '') + chunk;
        if (buf.length > 2097152) buf = buf.substring(buf.length - 1048576);
        var start = buf.indexOf('POST ');
        if (start < 0) { buffers[key] = buf.slice(-4096); return; }
        if (start > 0) buf = buf.substring(start);
        var headerEnd = buf.indexOf('\r\n\r\n');
        if (headerEnd < 0) { buffers[key] = buf; return; }
        var headers = buf.substring(0, headerEnd);
        var lm = headers.match(/Content-Length:\s*(\d+)/i);
        var length = lm ? parseInt(lm[1], 10) : 0;
        var total = headerEnd + 4 + length;
        if (length > 0 && buf.length < total) { buffers[key] = buf; return; }
        parseHttp(length > 0 ? buf.substring(0, total) : buf);
        buffers[key] = buf.length > total ? buf.substring(total) : '';
    }
    function hookTls() {
        var ga = Process.findModuleByName('GameAssembly.dll');
        if (!ga) return false;
        var installFn = ga.findExportByName('il2cpp_unity_install_unitytls_interface');
        if (!installFn) return false;
        var rb = new Uint8Array(installFn.readByteArray(16));
        var realFn = installFn;
        if (rb[0] === 0xe9) {
            var off = rb[1] | (rb[2] << 8) | (rb[3] << 16) | (rb[4] << 24);
            if (off > 0x7fffffff) off -= 0x100000000;
            realFn = installFn.add(5 + off);
            rb = new Uint8Array(realFn.readByteArray(16));
        }
        var globalPtr = null;
        if (rb[0] === 0x48 && rb[1] === 0x89 && rb[2] === 0x0d) {
            var disp = rb[3] | (rb[4] << 8) | (rb[5] << 16) | (rb[6] << 24);
            if (disp > 0x7fffffff) disp -= 0x100000000;
            globalPtr = realFn.add(7 + disp);
        }
        if (!globalPtr) return false;
        var iface = globalPtr.readPointer();
        if (!iface || iface.isNull()) return false;
        var hookedTls = 0;
        [0xd0, 0xd8, 0xe0, 0xe8].forEach(function(off) {
            var addr = iface.add(off).readPointer();
            if (!addr || addr.isNull()) return;
            var key = 'tls_' + addr.toString();
            if (attached[key]) return;
            try {
                Interceptor.attach(addr, {
                    onEnter: function(args) {
                        var len = args[2].toInt32();
                        if (len <= 0 || len > 1048576 || args[1].isNull()) return;
                        try {
                            var bytes = args[1].readByteArray(len);
                            var u8 = new Uint8Array(bytes);
                            var s = '';
                            for (var i = 0; i < u8.length; i++) s += String.fromCharCode(u8[i]);
                            parseChunk(args[0].toString(), s);
                        } catch (e) {}
                    }
                });
                attached[key] = true;
                hookedTls++;
            } catch (e) {}
        });
        return hookedTls > 0;
    }
    var tlsDone = false;
    var timer = setInterval(function() {
        try {
            if (!tlsDone) tlsDone = hookTls();
            if (tlsDone) { send({type: 'status', msg: 'TLS hooks active'}); clearInterval(timer); }
        } catch (e) {}
    }, 1000);
})();
'''

def on_message(message, data):
    if message.get('type') == 'error':
        print(f"[Frida Error] {message.get('description')}")
        return
    payload = message.get('payload') or {}
    if payload.get('type') == 'endpoint':
        ep = payload['endpoint']
        ver = f"APP-VER={payload.get('app_ver')} RES-VER={payload.get('res_ver')}"
        dev = f"Device={payload.get('device')}"
        print(f"[GAME] {ep}  ({ver}  {dev}  len={payload.get('content_length')})")
    elif payload.get('type') == 'status':
        print(f"[OK] {payload.get('msg')}")

print(f"Attaching to {PROCESS_NAME}...")
try:
    session = frida.attach(PROCESS_NAME)
except Exception as e:
    print(f"Failed to attach: {e}")
    print("Make sure the game is running first!")
    sys.exit(1)

script = session.create_script(JS_CODE)
script.on('message', on_message)
script.load()
print("Waiting for TLS hooks (may take a few seconds)...")
print("Then navigate in-game and start a training run. Press Ctrl+C to stop.\n")

try:
    while True:
        time.sleep(1)
except KeyboardInterrupt:
    print("\nDone.")
    session.detach()
