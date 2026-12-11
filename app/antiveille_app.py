# AntiVeille - application avec interface (Windows, Linux, macOS)
# Aucune librairie a installer : Python 3 + tkinter suffisent.
import tkinter as tk
from tkinter import ttk, messagebox
import threading, time, random, json, re, os, sys, ctypes, ctypes.util, shutil, subprocess

OS = "win" if sys.platform == "win32" else "mac" if sys.platform == "darwin" else "linux"


def _no_inhibit():
    return []


# ======================= WINDOWS =======================
if OS == "win":
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception:
        pass
    user32 = ctypes.windll.user32
    kernel32 = ctypes.windll.kernel32
    ES_CONTINUOUS, ES_SYSTEM, ES_DISPLAY = 0x80000000, 0x1, 0x2

    class POINT(ctypes.Structure):
        _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]

    def get_pos():
        p = POINT()
        user32.GetCursorPos(ctypes.byref(p))
        return p.x, p.y

    def set_pos(x, y):
        user32.SetCursorPos(int(x), int(y))

    VK = {"SHIFT": 0x10, "CTRL": 0x11, "ALT": 0x12, "ESPACE": 0x20, "ENTREE": 0x0D, "ECHAP": 0x1B}
    for _i in range(13, 25):
        VK["F%d" % _i] = 0x7C + (_i - 13)

    def press_key(name):
        name = name.strip().upper()
        vk = VK.get(name) or (ord(name) if len(name) == 1 else None)
        if vk:
            user32.keybd_event(vk, 0, 0, 0)
            user32.keybd_event(vk, 0, 2, 0)

    def click(btn):
        if btn.strip().lower().startswith("d"):
            user32.mouse_event(0x0008, 0, 0, 0, 0)
            user32.mouse_event(0x0010, 0, 0, 0, 0)
        else:
            user32.mouse_event(0x0002, 0, 0, 0, 0)
            user32.mouse_event(0x0004, 0, 0, 0, 0)

    def awake():
        kernel32.SetThreadExecutionState(ES_CONTINUOUS | ES_SYSTEM | ES_DISPLAY)

    start_inhibit = _no_inhibit

    def release(procs):
        kernel32.SetThreadExecutionState(ES_CONTINUOUS)

# ======================= MACOS =======================
elif OS == "mac":
    cg = ctypes.CDLL("/System/Library/Frameworks/ApplicationServices.framework/ApplicationServices")
    cf = ctypes.CDLL("/System/Library/Frameworks/CoreFoundation.framework/CoreFoundation")

    class CGPoint(ctypes.Structure):
        _fields_ = [("x", ctypes.c_double), ("y", ctypes.c_double)]

    cg.CGEventCreate.restype = ctypes.c_void_p
    cg.CGEventCreate.argtypes = [ctypes.c_void_p]
    cg.CGEventGetLocation.restype = CGPoint
    cg.CGEventGetLocation.argtypes = [ctypes.c_void_p]
    cg.CGEventCreateMouseEvent.restype = ctypes.c_void_p
    cg.CGEventCreateMouseEvent.argtypes = [ctypes.c_void_p, ctypes.c_uint32, CGPoint, ctypes.c_uint32]
    cg.CGEventPost.argtypes = [ctypes.c_uint32, ctypes.c_void_p]
    cf.CFRelease.argtypes = [ctypes.c_void_p]

    def get_pos():
        e = cg.CGEventCreate(None)
        p = cg.CGEventGetLocation(e)
        cf.CFRelease(e)
        return p.x, p.y

    def _mouse(kind, x, y, btn=0):
        e = cg.CGEventCreateMouseEvent(None, kind, CGPoint(x, y), btn)
        cg.CGEventPost(0, e)
        cf.CFRelease(e)

    def set_pos(x, y):
        _mouse(5, x, y)  # mouvement de souris

    def click(btn):
        x, y = get_pos()
        down, up, b = (3, 4, 1) if btn.strip().lower().startswith("d") else (1, 2, 0)
        _mouse(down, x, y, b)
        _mouse(up, x, y, b)

    MAC_CODES = {"F13": 105, "F14": 107, "F15": 113, "F16": 106, "F17": 64, "F18": 79, "F19": 80,
                 "SHIFT": 56, "CTRL": 59, "ALT": 58, "ESPACE": 49, "ENTREE": 36, "ECHAP": 53}

    def press_key(name):
        name = name.strip().upper()
        if name in MAC_CODES:
            script = 'tell application "System Events" to key code %d' % MAC_CODES[name]
        elif len(name) == 1 and name.isalnum():
            script = 'tell application "System Events" to keystroke "%s"' % name.lower()
        else:
            return
        subprocess.run(["osascript", "-e", script], capture_output=True)

    def awake():
        pass

    def start_inhibit():
        try:
            return [subprocess.Popen(["caffeinate", "-dis"])]
        except Exception:
            return []

    def release(procs):
        for p in procs:
            try:
                p.terminate()
            except Exception:
                pass

# ======================= LINUX =======================
else:
    x11 = xtst = dpy = root_win = None
    try:
        _n1, _n2 = ctypes.util.find_library("X11"), ctypes.util.find_library("Xtst")
        if _n1 and _n2:
            x11, xtst = ctypes.CDLL(_n1), ctypes.CDLL(_n2)
            x11.XInitThreads()
            x11.XOpenDisplay.restype = ctypes.c_void_p
            x11.XOpenDisplay.argtypes = [ctypes.c_char_p]
            dpy = x11.XOpenDisplay(None)
            if dpy:
                x11.XDefaultRootWindow.restype = ctypes.c_ulong
                x11.XDefaultRootWindow.argtypes = [ctypes.c_void_p]
                root_win = x11.XDefaultRootWindow(dpy)
                x11.XFlush.argtypes = [ctypes.c_void_p]
                x11.XWarpPointer.argtypes = [ctypes.c_void_p, ctypes.c_ulong, ctypes.c_ulong] + [ctypes.c_int] * 6
                x11.XQueryPointer.argtypes = [ctypes.c_void_p, ctypes.c_ulong,
                                              ctypes.POINTER(ctypes.c_ulong), ctypes.POINTER(ctypes.c_ulong)] \
                    + [ctypes.POINTER(ctypes.c_int)] * 4 + [ctypes.POINTER(ctypes.c_uint)]
                x11.XStringToKeysym.restype = ctypes.c_ulong
                x11.XStringToKeysym.argtypes = [ctypes.c_char_p]
                x11.XKeysymToKeycode.restype = ctypes.c_ubyte
                x11.XKeysymToKeycode.argtypes = [ctypes.c_void_p, ctypes.c_ulong]
                xtst.XTestFakeKeyEvent.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_int, ctypes.c_ulong]
                xtst.XTestFakeButtonEvent.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_int, ctypes.c_ulong]
    except Exception:
        dpy = None

    def get_pos():
        if not dpy:
            return 0, 0
        a, b = ctypes.c_ulong(), ctypes.c_ulong()
        rx, ry, wx, wy = (ctypes.c_int() for _ in range(4))
        m = ctypes.c_uint()
        x11.XQueryPointer(dpy, root_win, ctypes.byref(a), ctypes.byref(b), ctypes.byref(rx), ctypes.byref(ry),
                          ctypes.byref(wx), ctypes.byref(wy), ctypes.byref(m))
        return rx.value, ry.value

    def set_pos(x, y):
        if dpy:
            x11.XWarpPointer(dpy, 0, root_win, 0, 0, 0, 0, int(x), int(y))
            x11.XFlush(dpy)

    X_KEYS = {"SHIFT": "Shift_L", "CTRL": "Control_L", "ALT": "Alt_L", "ESPACE": "space",
              "ENTREE": "Return", "ECHAP": "Escape"}

    def press_key(name):
        if not dpy:
            return
        name = name.strip()
        sym = X_KEYS.get(name.upper()) or (name.upper() if name.upper().startswith("F") and len(name) > 1 else name.lower())
        code = x11.XKeysymToKeycode(dpy, x11.XStringToKeysym(sym.encode()))
        if code:
            xtst.XTestFakeKeyEvent(dpy, code, 1, 0)
            xtst.XTestFakeKeyEvent(dpy, code, 0, 0)
            x11.XFlush(dpy)

    def click(btn):
        if dpy:
            b = 3 if btn.strip().lower().startswith("d") else 1
            xtst.XTestFakeButtonEvent(dpy, b, 1, 0)
            xtst.XTestFakeButtonEvent(dpy, b, 0, 0)
            x11.XFlush(dpy)

    _last_ping = [0.0]

    def awake():
        # filet de securite : reinitialise l'economiseur d'ecran toutes les 30 s
        if time.time() - _last_ping[0] > 30:
            _last_ping[0] = time.time()
            for cmd in (["xdg-screensaver", "reset"],):
                if shutil.which(cmd[0]):
                    try:
                        subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                    except Exception:
                        pass

    def start_inhibit():
        procs = []
        cmds = []
        if shutil.which("systemd-inhibit"):
            cmds.append(["systemd-inhibit", "--what=idle:sleep", "--who=AntiVeille",
                         "--why=AntiVeille actif", "sleep", "infinity"])
        if shutil.which("gnome-session-inhibit"):
            cmds.append(["gnome-session-inhibit", "--inhibit", "suspend:idle", "--reason", "AntiVeille",
                         "sleep", "infinity"])
        for c in cmds:
            try:
                procs.append(subprocess.Popen(c, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
            except Exception:
                pass
        return procs

    def release(procs):
        for p in procs:
            try:
                p.terminate()
            except Exception:
                pass


def fnum(v, default=0.0):
    try:
        return float(str(v).replace(",", "."))
    except Exception:
        return default


def parse_duration(s):
    s = s.strip().lower().replace(" ", "")
    if not s:
        return None
    m = re.fullmatch(r"(\d+):(\d{1,2})(?::(\d{1,2}))?", s)
    if m:
        return int(m[1]) * 3600 + int(m[2]) * 60 + int(m[3] or 0)
    if re.fullmatch(r"\d+(\.\d+)?", s):
        return float(s) * 60  # un nombre seul = minutes
    m = re.fullmatch(r"(?:(\d+)h)?(?:(\d+)(?:min|m)?)?(?:(\d+)s)?", s)
    if m and any(g is not None for g in m.groups()):
        h, mi, se = (int(g) if g else 0 for g in m.groups())
        return h * 3600 + mi * 60 + se
    return None


def fmt(sec):
    sec = max(0, int(sec))
    return "%d:%02d:%02d" % (sec // 3600, sec % 3600 // 60, sec % 60)


DIR = os.path.join(os.path.expanduser("~"), ".antiveille")
os.makedirs(DIR, exist_ok=True)
SET_FILE = os.path.join(DIR, "parametres.json")
BLK_FILE = os.path.join(DIR, "blocs.json")

DEFAULTS = {
    "distance": "1", "move_time": "0.05", "count": "1",
    "imin": "20", "imax": "30", "direction": "Aléatoire",
    "back": True, "f15": False,
}

# type: (modèle, paramètres par défaut, couleur)
BLOCKS = {
    "move": ("Bouger la souris de X={dx} Y={dy} px en {t} s", {"dx": "10", "dy": "0", "t": "0.3"}, "#4C97FF"),
    "jiggle": ("Mouvement anti-veille (paramètres)", {}, "#4C97FF"),
    "click": ("Cliquer ({btn}: gauche / droit)", {"btn": "gauche"}, "#4C97FF"),
    "key": ("Appuyer sur la touche {key}", {"key": "F15"}, "#59C059"),
    "wait": ("Attendre {s} s", {"s": "5"}, "#FFBF00"),
    "waitrand": ("Attendre entre {a} et {b} s", {"a": "20", "b": "30"}, "#FFBF00"),
    "repeat": ("Répéter {n} fois", {"n": "3"}, "#FFAB19"),
    "forever": ("Répéter indéfiniment", {}, "#FFAB19"),
    "end": ("Fin", {}, "#FFAB19"),
}


class App:
    def __init__(self, root):
        self.root = root
        root.title("AntiVeille")
        root.geometry("560x620")
        self.ev = None
        self.th = None
        self.mode = None
        self.t0 = 0
        self.end = None
        self.msg = ""
        self.cfg = dict(DEFAULTS)
        try:
            self.cfg.update(json.load(open(SET_FILE, encoding="utf-8")))
        except Exception:
            pass
        try:
            self.prog = json.load(open(BLK_FILE, encoding="utf-8"))
        except Exception:
            self.prog = [
                {"t": "forever", "p": {}},
                {"t": "jiggle", "p": {}},
                {"t": "waitrand", "p": {"a": "20", "b": "30"}},
                {"t": "end", "p": {}},
            ]

        self.status = tk.StringVar(value="Inactif")
        ttk.Label(root, textvariable=self.status, font=("Segoe UI", 12, "bold")).pack(pady=(8, 0))
        nb = ttk.Notebook(root)
        nb.pack(fill="both", expand=True, padx=8, pady=8)
        self.build_timer(nb)
        self.build_server(nb)
        self.build_settings(nb)
        self.build_blocks(nb)
        ttk.Button(root, text="⏹ Tout arrêter", command=self.stop_run).pack(pady=(0, 8))
        root.protocol("WM_DELETE_WINDOW", self.on_close)
        self.refresh()

    # ---------- moteur ----------
    def launch(self, mode, fn):
        self.stop_run()
        ev = threading.Event()
        self.ev, self.mode, self.t0, self.end, self.msg = ev, mode, time.time(), None, ""

        def work():
            procs = start_inhibit()
            try:
                fn(ev)
            except Exception as e:
                self.msg = "Erreur : %s" % e
            finally:
                release(procs)
                if self.ev is ev:
                    self.mode = None

        self.th = threading.Thread(target=work, daemon=True)
        self.th.start()

    def stop_run(self):
        if self.ev:
            self.ev.set()
            self.ev = None
        self.mode = None

    def nap(self, ev, secs):
        end = time.time() + secs
        while not ev.is_set():
            awake()
            r = end - time.time()
            if r <= 0:
                return True
            ev.wait(min(0.5, r))
        return False

    def interval(self):
        a, b = fnum(self.cfg["imin"], 20), fnum(self.cfg["imax"], 30)
        if b < a:
            a, b = b, a
        return max(0.5, random.uniform(a, b))

    def move_smooth(self, dx, dy, dur, ev):
        x0, y0 = get_pos()
        steps = int(max(abs(dx), abs(dy), 1))
        steps = max(1, min(steps, int(dur / 0.01) or 1))
        for i in range(1, steps + 1):
            if ev.is_set():
                return
            set_pos(x0 + dx * i / steps, y0 + dy * i / steps)
            time.sleep(dur / steps)

    def jiggle(self, ev):
        d = fnum(self.cfg["distance"], 1)
        dur = max(0.0, fnum(self.cfg["move_time"], 0.05))
        n = max(1, int(fnum(self.cfg["count"], 1)))
        for _ in range(n):
            mode = self.cfg["direction"]
            if mode == "Horizontal":
                vx, vy = 1, 0
            elif mode == "Vertical":
                vx, vy = 0, 1
            else:
                vx, vy = random.choice([(1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, -1)])
            self.move_smooth(vx * d, vy * d, dur, ev)
            if self.cfg["back"]:
                self.move_smooth(-vx * d, -vy * d, dur, ev)
        if self.cfg["f15"]:
            press_key("F15")

    def keep_loop(self, ev, until=None):
        nxt = time.time() + self.interval()
        while not ev.is_set():
            awake()
            if until and time.time() >= until:
                return True
            if time.time() >= nxt:
                self.jiggle(ev)
                nxt = time.time() + self.interval()
            ev.wait(0.5)
        return False

    # ---------- onglet minuteur ----------
    def build_timer(self, nb):
        f = ttk.Frame(nb, padding=16)
        nb.add(f, text="Minuteur")
        ttk.Label(f, text="Durée (ex. 1h24min, 45min, 1:30, 90 = minutes)").pack(anchor="w")
        self.dur = tk.StringVar(value="1h")
        ttk.Entry(f, textvariable=self.dur, font=("Segoe UI", 16)).pack(fill="x", pady=8)
        ttk.Button(f, text="▶ Démarrer le minuteur", command=self.start_timer).pack(fill="x")
        self.lbl_timer = ttk.Label(f, text="", font=("Segoe UI", 28, "bold"))
        self.lbl_timer.pack(pady=20)
        self.bar = ttk.Progressbar(f, maximum=100)
        self.bar.pack(fill="x")
        ttk.Label(f, text="Le PC reste éveillé pendant la durée, puis redevient normal.\n"
                          "Tu peux changer de fenêtre ou réduire l'app : elle continue.",
                  foreground="#666").pack(pady=16)

    def start_timer(self):
        secs = parse_duration(self.dur.get())
        if not secs:
            messagebox.showerror("Durée invalide", "Exemples : 1h24min, 45min, 1:30, 90")
            return

        def run(ev):
            self.end = time.time() + secs
            self.total = secs
            done = self.keep_loop(ev, until=self.end)
            if done:
                self.msg = "Terminé ✔ — la veille est de nouveau autorisée"

        self.launch("timer", run)

    # ---------- onglet serveur ----------
    def build_server(self, nb):
        f = ttk.Frame(nb, padding=16)
        nb.add(f, text="Mode serveur")
        ttk.Label(f, text="Le PC ne se mettra jamais en veille,\nsans limite de temps, jusqu'à ce que tu arrêtes ici.",
                  font=("Segoe UI", 11)).pack(anchor="w")
        self.btn_srv = ttk.Button(f, text="▶ Activer le mode serveur", command=self.toggle_server)
        self.btn_srv.pack(fill="x", pady=16, ipady=8)
        self.lbl_srv = ttk.Label(f, text="", font=("Segoe UI", 20, "bold"))
        self.lbl_srv.pack(pady=10)
        ttk.Label(f, text="Tu peux fermer la page / réduire l'app : ça continue.\n"
                          "Pour arrêter : reviens ici et clique sur Arrêter.",
                  foreground="#666").pack(pady=8)

    def toggle_server(self):
        if self.mode == "server":
            self.stop_run()
        else:
            self.launch("server", lambda ev: self.keep_loop(ev))

    # ---------- onglet paramètres ----------
    def build_settings(self, nb):
        f = ttk.Frame(nb, padding=16)
        nb.add(f, text="Paramètres")
        self.vars = {}
        rows = [
            ("distance", "Distance du déplacement (pixels)"),
            ("move_time", "Durée d'un déplacement (s) — petit = rapide"),
            ("count", "Nombre de mouvements à chaque fois"),
            ("imin", "Intervalle minimum (s)"),
            ("imax", "Intervalle maximum (s)"),
        ]
        r = 0
        for key, label in rows:
            ttk.Label(f, text=label).grid(row=r, column=0, sticky="w", pady=6)
            v = tk.StringVar(value=str(self.cfg[key]))
            v.trace_add("write", lambda *a, k=key, v=v: self.set_cfg(k, v.get()))
            ttk.Entry(f, textvariable=v, width=8).grid(row=r, column=1, padx=10)
            self.vars[key] = v
            r += 1
        ttk.Label(f, text="Direction").grid(row=r, column=0, sticky="w", pady=6)
        d = tk.StringVar(value=self.cfg["direction"])
        d.trace_add("write", lambda *a: self.set_cfg("direction", d.get()))
        ttk.Combobox(f, textvariable=d, values=["Aléatoire", "Horizontal", "Vertical"],
                     state="readonly", width=12).grid(row=r, column=1, padx=10)
        r += 1
        for key, label in [("back", "Revenir à la position de départ"),
                           ("f15", "Appuyer aussi sur la touche F15 (invisible)")]:
            v = tk.BooleanVar(value=bool(self.cfg[key]))
            v.trace_add("write", lambda *a, k=key, v=v: self.set_cfg(k, v.get()))
            ttk.Checkbutton(f, text=label, variable=v).grid(row=r, column=0, columnspan=2, sticky="w", pady=4)
            r += 1
        ttk.Button(f, text="Tester le mouvement", command=self.test_jiggle).grid(row=r, column=0, columnspan=2, pady=14, sticky="we")
        ttk.Label(f, text="Les changements s'appliquent tout de suite, même en cours.\n"
                          "Défaut d'origine : 1 px, toutes les 20–30 s.", foreground="#666").grid(row=r + 1, column=0, columnspan=2)

    def set_cfg(self, k, v):
        self.cfg[k] = v
        try:
            json.dump(self.cfg, open(SET_FILE, "w", encoding="utf-8"))
        except Exception:
            pass

    def test_jiggle(self):
        ev = threading.Event()
        threading.Thread(target=lambda: self.jiggle(ev), daemon=True).start()

    # ---------- onglet blocs ----------
    def build_blocks(self, nb):
        f = ttk.Frame(nb, padding=6)
        nb.add(f, text="Blocs")
        left = ttk.Frame(f)
        left.pack(side="left", fill="y", padx=(0, 6))
        ttk.Label(left, text="Ajouter :").pack(anchor="w")
        names = {"move": "Bouger souris", "jiggle": "Anti-veille", "click": "Cliquer", "key": "Touche",
                 "wait": "Attendre", "waitrand": "Attendre aléa.", "repeat": "Répéter N fois",
                 "forever": "Répéter ∞", "end": "Fin"}
        for t, n in names.items():
            lb = tk.Label(left, text=n, bg=BLOCKS[t][2], fg="white", width=16, pady=4,
                          font=("Segoe UI", 9, "bold"), cursor="hand2")
            lb.bind("<Button-1>", lambda e, t=t: self.add_block(t))
            lb.pack(pady=2)
        right = ttk.Frame(f)
        right.pack(side="left", fill="both", expand=True)
        bar = ttk.Frame(right)
        bar.pack(fill="x")
        ttk.Button(bar, text="▶ Lancer", command=self.run_blocks).pack(side="left")
        ttk.Button(bar, text="🗑 Vider", command=self.clear_blocks).pack(side="left", padx=6)
        self.cv = tk.Canvas(right, highlightthickness=0)
        sb = ttk.Scrollbar(right, orient="vertical", command=self.cv.yview)
        self.inner = ttk.Frame(self.cv)
        self.inner.bind("<Configure>", lambda e: self.cv.configure(scrollregion=self.cv.bbox("all")))
        self.cv.create_window((0, 0), window=self.inner, anchor="nw")
        self.cv.configure(yscrollcommand=sb.set)
        self.cv.pack(side="left", fill="both", expand=True, pady=6)
        sb.pack(side="right", fill="y")
        self.render_blocks()

    def add_block(self, t):
        self.prog.append({"t": t, "p": dict(BLOCKS[t][1])})
        self.render_blocks()

    def clear_blocks(self):
        self.prog.clear()
        self.render_blocks()

    def save_blocks(self):
        try:
            json.dump(self.prog, open(BLK_FILE, "w", encoding="utf-8"))
        except Exception:
            pass

    def render_blocks(self):
        for w in self.inner.winfo_children():
            w.destroy()
        depth = 0
        for i, b in enumerate(self.prog):
            if b["t"] == "end":
                depth = max(0, depth - 1)
            tpl, _, col = BLOCKS[b["t"]]
            row = tk.Frame(self.inner, bg=col)
            row.pack(anchor="w", pady=1, padx=(depth * 22, 0))
            for part in re.split(r"(\{\w+\})", tpl):
                if part.startswith("{"):
                    k = part[1:-1]
                    v = tk.StringVar(value=str(b["p"].get(k, "")))
                    v.trace_add("write", lambda *a, b=b, k=k, v=v: (b["p"].__setitem__(k, v.get()), self.save_blocks()))
                    tk.Entry(row, textvariable=v, width=6, justify="center").pack(side="left", padx=2, pady=3)
                elif part:
                    tk.Label(row, text=part, bg=col, fg="white", font=("Segoe UI", 9, "bold")).pack(side="left")
            for txt, cmd in (("▲", lambda i=i: self.move_block(i, -1)), ("▼", lambda i=i: self.move_block(i, 1)),
                             ("✕", lambda i=i: self.del_block(i))):
                tk.Button(row, text=txt, command=cmd, relief="flat", width=2).pack(side="left", padx=1)
            if b["t"] in ("repeat", "forever"):
                depth += 1
        self.save_blocks()

    def move_block(self, i, d):
        j = i + d
        if 0 <= j < len(self.prog):
            self.prog[i], self.prog[j] = self.prog[j], self.prog[i]
            self.render_blocks()

    def del_block(self, i):
        del self.prog[i]
        self.render_blocks()

    def build_tree(self):
        root, stack = [], []
        cur = root
        for b in self.prog:
            if b["t"] in ("repeat", "forever"):
                node = {"b": b, "kids": []}
                cur.append(node)
                stack.append(cur)
                cur = node["kids"]
            elif b["t"] == "end":
                if stack:
                    cur = stack.pop()
            else:
                cur.append({"b": b})
        return root

    def run_nodes(self, nodes, ev):
        for n in nodes:
            if ev.is_set():
                return
            b = n["b"]
            t, p = b["t"], b["p"]
            if t == "move":
                self.move_smooth(fnum(p.get("dx")), fnum(p.get("dy")), max(0.0, fnum(p.get("t"), 0.3)), ev)
            elif t == "jiggle":
                self.jiggle(ev)
            elif t == "click":
                click(p.get("btn", "gauche"))
            elif t == "key":
                press_key(p.get("key", "F15"))
            elif t == "wait":
                self.nap(ev, fnum(p.get("s"), 1))
            elif t == "waitrand":
                a, c = fnum(p.get("a"), 1), fnum(p.get("b"), 2)
                self.nap(ev, random.uniform(min(a, c), max(a, c)))
            elif t == "repeat":
                for _ in range(max(0, int(fnum(p.get("n"), 1)))):
                    if ev.is_set():
                        return
                    self.run_nodes(n["kids"], ev)
            elif t == "forever":
                while not ev.is_set():
                    self.run_nodes(n["kids"], ev)
                    self.nap(ev, 0.1)

    def run_blocks(self):
        tree = self.build_tree()

        def run(ev):
            awake()
            self.run_nodes(tree, ev)
            if not ev.is_set():
                self.msg = "Script terminé ✔"

        self.launch("blocks", run)

    # ---------- affichage ----------
    def refresh(self):
        m = self.mode
        now = time.time()
        if m == "timer" and self.end:
            left = self.end - now
            self.lbl_timer.config(text=fmt(left))
            self.bar["value"] = 100 * (1 - left / max(1, self.total))
            self.status.set("⏳ Minuteur en cours — PC éveillé")
        elif m == "server":
            self.status.set("🟢 Mode serveur actif — jamais de veille")
        elif m == "blocks":
            self.status.set("🧩 Script en blocs en cours")
        else:
            self.status.set(self.msg or "Inactif")
            self.lbl_timer.config(text="")
            self.bar["value"] = 0
        self.lbl_srv.config(text=("En marche depuis " + fmt(now - self.t0)) if m == "server" else "")
        self.btn_srv.config(text="⏹ Arrêter le mode serveur" if m == "server" else "▶ Activer le mode serveur")
        self.root.after(500, self.refresh)

    def on_close(self):
        if self.mode:
            r = messagebox.askyesnocancel(
                "AntiVeille tourne encore",
                "Oui = arrêter et quitter\nNon = réduire (continue en arrière-plan)\nAnnuler = rester")
            if r is None:
                return
            if r is False:
                self.root.iconify()
                return
        th = self.th
        self.stop_run()
        if th:
            th.join(2)
        self.root.destroy()


if __name__ == "__main__":
    r = tk.Tk()
    App(r)
    r.mainloop()
