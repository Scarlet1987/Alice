#!/usr/bin/env python3
"""Alice installer window — Elaina flow 2026-12-27:
1 choose where models live (new folder or existing Ollama models folder),
2 click Hardware identifier, 3 recommendations pop up, pick a model
(or one already in that folder, or type a custom name), then Install.
Stdlib tkinter only, so it runs on a fresh Windows/Linux Python.
"""
import os
import sys
import threading

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hardware_id import detect  # noqa: E402
from sizing import custom_fit, model_plan, recommended_models  # noqa: E402
import install_alice  # noqa: E402

BG, PANEL, GOLD, SAGE, MUTED = "#0a160f", "#111e18", "#e9c349", "#e0f6e8", "#9bb0a3"


def build(root):
    import tkinter as tk
    from tkinter import filedialog

    root.title("Install Alice")
    root.configure(bg=BG)
    root.geometry("680x470")  # first screen: location + identifier only
    dest = install_alice.DEST
    state = {"hw": None, "recs": [], "found": []}

    def label(text, size=12, color=SAGE, bold=False):
        w = tk.Label(root, text=text, bg=BG, fg=color, anchor="w",
                     font=("Segoe UI", size, "bold" if bold else "normal"),
                     wraplength=600, justify="left")
        w.pack(fill="x", padx=20, pady=(10, 2))
        return w

    def entry(default=""):
        e = tk.Entry(root, bg=PANEL, fg=SAGE, insertbackground=GOLD,
                     font=("Segoe UI", 11))
        e.insert(0, default)
        e.pack(fill="x", padx=20, pady=2)
        return e

    def button(text, cmd, gold=False):
        b = tk.Button(root, text=text, command=cmd, font=("Segoe UI", 11, "bold"),
                      bg=GOLD if gold else PANEL, fg="#0a160f" if gold else SAGE,
                      activebackground=GOLD, relief="flat", padx=14, pady=8)
        b.pack(anchor="w", padx=20, pady=6)
        return b

    label("Install Alice", 20, GOLD, True)
    label("1. Choose where your models live", 13, SAGE, True)
    label("Download new models into this folder, or point Alice at the folder "
          "where all your models are already stored.", 11, MUTED)
    models_entry = entry(os.path.join(dest, "models"))
    existing_var = tk.BooleanVar(value=False)
    tk.Checkbutton(root, text="This is my existing Ollama models folder",
                   variable=existing_var, bg=BG, fg=SAGE, selectcolor=PANEL,
                   font=("Segoe UI", 11)).pack(anchor="w", padx=20)

    def browse():
        picked = filedialog.askdirectory(title="Choose models folder")
        if picked:
            models_entry.delete(0, "end")
            models_entry.insert(0, picked)
            if install_alice.list_existing_models(picked):
                existing_var.set(True)
    button("Browse…", browse)

    label("2. Hardware identifier", 13, SAGE, True)
    hw_label = label("Not identified yet.", 11, MUTED)
    button("Identify my hardware", lambda: state["identify"](), gold=True)
    step3 = tk.Frame(root, bg=BG)  # revealed after identify: no empty boxes on first screen
    def label3(text, size=12, color=SAGE, bold=False):
        w = tk.Label(step3, text=text, bg=BG, fg=color, anchor="w",
                     font=("Segoe UI", size, "bold" if bold else "normal"),
                     wraplength=600, justify="left")
        w.pack(fill="x", padx=20, pady=(10, 2)); return w
    label3("3. Recommended models", 13, SAGE, True)
    rec_box = tk.Listbox(step3, bg=PANEL, fg=SAGE, font=("Segoe UI", 11),
                         height=4, selectbackground="#145a38")
    rec_box.pack(fill="x", padx=20, pady=2)
    label3("…or type a custom Ollama model name:", 11, MUTED)
    custom_entry = tk.Entry(step3, bg=PANEL, fg=SAGE, insertbackground=GOLD, font=("Segoe UI", 11))
    custom_entry.pack(fill="x", padx=20, pady=2)
    fit_label = label3("", 11, MUTED)

    def identify():
        hw = detect()
        state["hw"] = hw
        plan = model_plan(hw["vramMb"], hw["vendor"])
        hw_label.config(text=f"{hw['gpuName']} ({hw['vendor']}, "
                             f"{hw['vramMb']} MB VRAM)\n{plan['plain']}")
        recs = recommended_models(hw["vramMb"], hw["vendor"])
        found = install_alice.list_existing_models(models_entry.get().strip())
        state["recs"], state["found"] = recs, found
        rec_box.delete(0, "end")
        for r in recs:
            rec_box.insert("end", f"{r['model']} · {r['approx_gb']} GB · window {r['num_ctx']} — {r['plain']}")
        for name in found:
            rec_box.insert("end", f"Already in your folder — {name}")
        rec_box.selection_set(0)
        step3.pack(fill="x")
        row.pack(anchor="w", padx=20, pady=8)
        root.geometry("680x860")
    state["identify"] = identify

    log = tk.Text(root, bg=PANEL, fg=SAGE, font=("Consolas", 10), height=3)

    def chosen_model():
        custom = custom_entry.get().strip()
        if custom:
            if state["hw"]:
                fit_label.config(text=custom_fit(custom, state["hw"]["vramMb"])["plain"])
            return custom
        sel = rec_box.curselection()
        if sel:
            i = sel[0]
            if i < len(state["recs"]):
                return state["recs"][i]["model"]
            return state["found"][i - len(state["recs"])]
        return None

    def run_install(add_only=False):
        if state["hw"] is None:
            identify()
        model = chosen_model()
        folder = models_entry.get().strip() or os.path.join(dest, "models")
        args = ["--yes", "--dest", dest, "--model", model or ""]
        args += (["--existing-models-dir", folder] if existing_var.get()
                 else ["--models-dir", folder])
        if add_only:
            args.append("--add-model")
        log.pack(fill="both", expand=True, padx=20, pady=6)
        log.insert("end", "Working… downloads can take a while.\n")
        log.see("end")

        class Tee:
            def write(self, text):
                root.after(0, lambda: (log.insert("end", text), log.see("end")))
            def flush(self):
                pass
        def work():
            old = sys.stdout
            sys.stdout = Tee()
            try:
                code = install_alice.main(args)
                print("Done." if code == 0 else f"Stopped (code {code}) — see above.")
            except Exception as e:  # plain words, never a stack wall
                print(f"Install hit a problem: {e}")
            finally:
                sys.stdout = old
        threading.Thread(target=work, daemon=True).start()

    row = tk.Frame(root, bg=BG)
    for text, cmd, gold in (("Install Alice", lambda: run_install(False), True),
                            ("Add this model later", lambda: run_install(True), False)):
        tk.Button(row, text=text, command=cmd, font=("Segoe UI", 11, "bold"),
                  bg=GOLD if gold else PANEL, fg="#0a160f" if gold else SAGE,
                  activebackground=GOLD, relief="flat", padx=14, pady=8).pack(side="left", padx=(0, 10))
    return state


def main():
    import tkinter as tk
    root = tk.Tk()
    build(root)
    root.mainloop()
    return 0


if __name__ == "__main__":
    sys.exit(main())
