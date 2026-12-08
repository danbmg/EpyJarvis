"""Console d'enregistrement : lance une vraie commande et affiche sa sortie en direct, en gros caractères
(lisible une fois la vidéo réduite). La sortie est aussi écrite dans un fichier journal.

python console.py <x> <y> <w> <h> <journal.txt> <titre> -- commande arguments...
"""

import ctypes
import os
import subprocess
import sys
import threading
import time
import tkinter as tk

ctypes.windll.shcore.SetProcessDpiAwareness(2)
sep = sys.argv.index("--")
x, y, w, h = (int(v) for v in sys.argv[1:5])
log_path, title = sys.argv[5], sys.argv[6]
command = sys.argv[sep + 1:]
cwd = os.environ.get("CONSOLE_CWD", os.getcwd())

root = tk.Tk()
root.title("PowerShell — " + title)
root.geometry("{}x{}+{}+{}".format(w, h, x, y))
root.configure(bg="#0c0c0c")
text = tk.Text(root, bg="#0c0c0c", fg="#d0d0d0", insertbackground="#d0d0d0", font=("Cascadia Mono", 14),
               borderwidth=0, padx=18, pady=14, wrap="char")
text.pack(fill="both", expand=True)
text.tag_configure("prompt", foreground="#f9f1a5")
text.tag_configure("ok", foreground="#16c60c", font=("Cascadia Mono", 14, "bold"))
text.tag_configure("bad", foreground="#e74856", font=("Cascadia Mono", 14, "bold"))
text.tag_configure("head", foreground="#3a96dd", font=("Cascadia Mono", 14, "bold"))

shown = [os.path.basename(command[0]).replace(".exe", "")] + command[1:]
text.insert("end", "PS {}> ".format(cwd), "prompt")
text.insert("end", " ".join(shown) + "\n")
chunks: list[str] = []
log = open(log_path, "w", encoding="utf-8")
log.write("PS {}> {}\n".format(cwd, " ".join(shown)))
start = time.time()


def reader(proc):
    while True:
        c = proc.stdout.read(1)
        if not c:
            break
        chunks.append(c)
    chunks.append(None)


def tag_for(line: str) -> str | None:
    s = line.strip()
    if s.endswith("... ok") or s == "OK" or s.startswith("OK (") or "✔" in s or s.startswith("✓"):
        return "ok"
    if "FAIL" in s or "ERROR" in s or s.startswith("✗") or "Traceback" in s:
        return "bad"
    if s.startswith("==") or s.startswith("Modèle") or s.startswith("Ran ") or s.startswith("▶"):
        return "head"
    return None


def pump():
    done = False
    while chunks:
        c = chunks.pop(0)
        if c is None:
            done = True
            break
        log.write(c if c != "\r" else "")
        if c == "\r":  # barre de progression : on réécrit la ligne
            text.delete("end-1c linestart", "end-1c")
        elif c == "\n":
            line = text.get("end-1c linestart", "end-1c")
            tag = tag_for(line)
            if tag:
                text.tag_add(tag, "end-1c linestart", "end-1c")
            text.insert("end", "\n")
        else:
            text.insert("end", c)
    text.see("end")
    if done:
        code = proc.wait()
        msg = "\n[terminé en {:.1f} s, code de sortie {}]\n".format(time.time() - start, code)
        text.insert("end", msg, "ok" if code == 0 else "bad")
        text.see("end")
        log.write(msg)
        log.close()
        return
    root.after(30, pump)


env = dict(os.environ, PYTHONUNBUFFERED="1", PYTHONIOENCODING="utf-8")
proc = subprocess.Popen(command, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env,
                        text=True, encoding="utf-8", errors="replace", creationflags=0x08000000)
threading.Thread(target=reader, args=(proc,), daemon=True).start()
root.after(30, pump)
root.mainloop()
