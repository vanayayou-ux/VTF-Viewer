import os
import io
import tkinter as tk
from tkinter import filedialog, messagebox
from PIL import Image, ImageTk
from srctools.vtf import VTF

# =====================================================
#  VTFViewer By IwanTriker (Updated with RAW export)
# =====================================================

THUMB_MAX = 1024

class VTFViewer(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("VTFViewer")
        self.geometry("1100x750")

        self.folder = None
        self.files = []
        self.index = 0
        self.curr_img = None
        self.photo = None
        self.scale = 1.0

        # UI
        left = tk.Frame(self, width=270)
        left.pack(side="left", fill="y")
        right = tk.Frame(self)
        right.pack(side="right", expand=True, fill="both")

        # Buttons
        btn_frame = tk.Frame(left)
        btn_frame.pack(fill="x", padx=6, pady=6)
        tk.Button(btn_frame, text="OpenFolder", command=self.select_folder).pack(side="left")
        tk.Button(btn_frame, text="Refresh", command=self.refresh).pack(side="left", padx=4)
        tk.Button(btn_frame, text="Save as PNG", command=self.export_png).pack(side="left", padx=4)
        tk.Button(btn_frame, text="Export RAW", command=self.export_raw).pack(side="left", padx=4)

        # File Manager
        self.listbox = tk.Listbox(left, width=40)
        self.listbox.pack(expand=True, fill="both", padx=6, pady=6)
        self.listbox.bind("<<ListboxSelect>>", self.on_list_select)
        self.listbox.bind("<Double-Button-1>", lambda e: self.open_selected())

        # Canvas
        self.canvas = tk.Canvas(right, bg="black")
        self.canvas.pack(expand=True, fill="both")

        # Keys
        self.bind("<Left>", lambda e: self.prev_image())
        self.bind("<Right>", lambda e: self.next_image())
        self.bind("<Key-plus>", lambda e: self.zoom(1.25))
        self.bind("<Key-minus>", lambda e: self.zoom(0.8))
        self.canvas.bind("<MouseWheel>", self.on_mouse_wheel)
        self.canvas.bind("<Button-4>", lambda e: self.zoom(1.1))
        self.canvas.bind("<Button-5>", lambda e: self.zoom(0.9))

    # -------------------------------------------------------
    # Find Folder
    # -------------------------------------------------------
    def select_folder(self):
        folder = filedialog.askdirectory()
        if folder:
            self.folder = folder
            self.refresh()

    def refresh(self):
        if not self.folder:
            return

        vtfs = []
        for root, _, files in os.walk(self.folder):
            for f in files:
                if f.lower().endswith(".vtf"):
                    vtfs.append(os.path.join(root, f))

        vtfs.sort()
        self.files = vtfs

        self.listbox.delete(0, tk.END)
        for p in vtfs:
            self.listbox.insert(tk.END, os.path.relpath(p, self.folder))

        if self.files:
            self.index = 0
            self.listbox.selection_set(0)
            self.open_selected()
        else:
            self.canvas.delete("all")
            messagebox.showinfo("VTF Viewer", "Files .vtf not found.")

    # -------------------------------------------------------
    # Load VTF
    # -------------------------------------------------------
    def load_vtf(self, path: str) -> Image.Image:
        """Loads VTF through srctools.vtf"""
        try:
            with open(path, "rb") as f:
                data = f.read()
            buffer = io.BytesIO(data)
            vtf = VTF.read(buffer)
            vtf.load()
            frame = vtf.get(frame=0)
            img = frame.to_PIL()
            return img
        except Exception as e:
            raise RuntimeError(f"Failed to load: {e}")

    # -------------------------------------------------------
    # Open File
    # -------------------------------------------------------
    def on_list_select(self, event=None):
        sel = self.listbox.curselection()
        if sel:
            self.index = sel[0]

    def open_selected(self):
        if not self.files:
            return
        self.index = max(0, min(self.index, len(self.files) - 1))
        path = self.files[self.index]

        try:
            img = self.load_vtf(path)
            w, h = img.size

            maxdim = max(w, h)
            if maxdim > THUMB_MAX:
                s = THUMB_MAX / maxdim
                img = img.resize((int(w*s), int(h*s)), Image.LANCZOS)

            self.curr_img = img
            self.scale = 1.0
            self.show_image()
            self.listbox.selection_clear(0, tk.END)
            self.listbox.selection_set(self.index)
            self.listbox.see(self.index)

        except Exception as e:
            messagebox.showerror("Error", f"{e}")

    # -------------------------------------------------------
    # Viewer
    # -------------------------------------------------------
    def show_image(self):
        self.canvas.delete("all")
        if not self.curr_img:
            return

        c_w = self.canvas.winfo_width() or 800
        c_h = self.canvas.winfo_height() or 600

        w, h = self.curr_img.size
        w2 = int(w * self.scale)
        h2 = int(h * self.scale)

        img_scaled = self.curr_img.resize((w2, h2), Image.LANCZOS)
        self.photo = ImageTk.PhotoImage(img_scaled)

        x = max((c_w - w2) // 2, 0)
        y = max((c_h - h2) // 2, 0)

        self.canvas.create_image(x, y, anchor="nw", image=self.photo)

        name = os.path.basename(self.files[self.index])
        self.title(f"VTF Viewer — {name} ({w2}x{h2})")

    # -------------------------------------------------------
    # Navigation
    # -------------------------------------------------------
    def prev_image(self):
        if not self.files:
            return
        self.index = (self.index - 1) % len(self.files)
        self.open_selected()

    def next_image(self):
        if not self.files:
            return
        self.index = (self.index + 1) % len(self.files)
        self.open_selected()

    # -------------------------------------------------------
    # Zoom
    # -------------------------------------------------------
    def zoom(self, factor):
        if not self.curr_img:
            return
        self.scale *= factor
        self.scale = max(0.05, min(self.scale, 8))
        self.show_image()

    def on_mouse_wheel(self, event):
        if event.delta > 0:
            self.zoom(1.1)
        else:
            self.zoom(0.9)

    # -------------------------------------------------------
    # Export PNG
    # -------------------------------------------------------
    def export_png(self):
        if not self.curr_img or not self.files:
            messagebox.showwarning("VTF Viewer", "No IMG to save.")
            return

        default_name = os.path.splitext(os.path.basename(self.files[self.index]))[0] + ".png"
        save_path = filedialog.asksaveasfilename(defaultextension=".png",
                                                 filetypes=[("PNG files", "*.png")],
                                                 initialfile=default_name)
        if save_path:
            try:
                self.curr_img.save(save_path, "PNG")
                messagebox.showinfo("VTF Viewer", f"Saved as {save_path}")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to save PNG: {e}")

    # -------------------------------------------------------
    # Export RAW
    # -------------------------------------------------------
    def export_raw(self):
        if not self.curr_img or not self.files:
            messagebox.showwarning("VTF Viewer", "No IMG to save.")
            return

        default_name = os.path.splitext(os.path.basename(self.files[self.index]))[0] + ".raw"
        save_path = filedialog.asksaveasfilename(defaultextension=".raw",
                                                 filetypes=[("RAW files", "*.raw")],
                                                 initialfile=default_name)
        if save_path:
            try:
                img_rgba = self.curr_img.convert("RGBA")
                data = img_rgba.tobytes()
                with open(save_path, "wb") as f:
                    f.write(data)
                messagebox.showinfo("VTF Viewer", f"Saved RAW as {save_path}")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to save RAW: {e}")


# =====================================================
#  Start
# =====================================================
if __name__ == "__main__":
    app = VTFViewer()
    app.mainloop()
