import os
import shutil
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog


class OpenFileManager(tk.Tk):
    def __init__(self, start_path=None):
        super().__init__()
        self.title("مدير ملفات مفتوح المصدر - Windows")
        self.geometry("920x560")

        self.current_path = start_path or os.path.expanduser("~")
        self.history = []
        self.history_index = -1
        self.clipboard_path = None
        self.clipboard_mode = None

        self._build_ui()
        self.navigate_to(self.current_path, add_history=True)

    def _build_ui(self):
        toolbar = ttk.Frame(self, padding=6)
        toolbar.pack(fill=tk.X)

        self.back_btn = ttk.Button(toolbar, text="← رجوع", command=self.go_back)
        self.back_btn.pack(side=tk.LEFT, padx=(0, 4))

        self.forward_btn = ttk.Button(toolbar, text="أمام →", command=self.go_forward)
        self.forward_btn.pack(side=tk.LEFT, padx=(0, 4))

        self.up_btn = ttk.Button(toolbar, text="↑ مستوى أعلى", command=self.go_up)
        self.up_btn.pack(side=tk.LEFT, padx=(0, 8))

        self.path_var = tk.StringVar()
        path_entry = ttk.Entry(toolbar, textvariable=self.path_var)
        path_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 6))
        path_entry.bind("<Return>", lambda e: self.navigate_to(self.path_var.get(), add_history=True))

        ttk.Button(toolbar, text="انتقال", command=lambda: self.navigate_to(self.path_var.get(), add_history=True)).pack(side=tk.LEFT)

        actions = ttk.Frame(self, padding=(6, 0, 6, 6))
        actions.pack(fill=tk.X)

        ttk.Button(actions, text="مجلد جديد", command=self.create_folder).pack(side=tk.LEFT, padx=2)
        ttk.Button(actions, text="إعادة تسمية", command=self.rename_item).pack(side=tk.LEFT, padx=2)
        ttk.Button(actions, text="نسخ", command=lambda: self.set_clipboard("copy")).pack(side=tk.LEFT, padx=2)
        ttk.Button(actions, text="قص", command=lambda: self.set_clipboard("move")).pack(side=tk.LEFT, padx=2)
        ttk.Button(actions, text="لصق", command=self.paste_item).pack(side=tk.LEFT, padx=2)
        ttk.Button(actions, text="حذف", command=self.delete_item).pack(side=tk.LEFT, padx=2)
        ttk.Button(actions, text="تحديث", command=self.refresh).pack(side=tk.RIGHT, padx=2)

        columns = ("name", "type", "size")
        self.tree = ttk.Treeview(self, columns=columns, show="headings", selectmode="browse")
        self.tree.heading("name", text="الاسم", anchor=tk.W)
        self.tree.heading("type", text="النوع", anchor=tk.W)
        self.tree.heading("size", text="الحجم", anchor=tk.E)

        self.tree.column("name", width=540, anchor=tk.W)
        self.tree.column("type", width=160, anchor=tk.W)
        self.tree.column("size", width=140, anchor=tk.E)

        scrollbar = ttk.Scrollbar(self, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)

        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(6, 0), pady=(0, 6))
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y, padx=(0, 6), pady=(0, 6))

        self.tree.bind("<Double-1>", self.on_double_click)
        self.tree.bind("<Return>", self.on_double_click)

        self.status_var = tk.StringVar(value="جاهز")
        status_bar = ttk.Label(self, textvariable=self.status_var, relief=tk.SUNKEN, anchor=tk.W, padding=(6, 3))
        status_bar.pack(fill=tk.X, side=tk.BOTTOM)

    def format_size(self, num_bytes):
        for unit in ("B", "KB", "MB", "GB", "TB"):
            if num_bytes < 1024:
                return f"{num_bytes:.1f} {unit}" if unit != "B" else f"{num_bytes} B"
            num_bytes /= 1024
        return f"{num_bytes:.1f} PB"

    def navigate_to(self, path, add_history=False):
        path = os.path.abspath(os.path.expanduser(path))
        if not os.path.exists(path) or not os.path.isdir(path):
            messagebox.showerror("خطأ", f"المسار غير موجود:\n{path}")
            return

        try:
            entries = os.listdir(path)
        except PermissionError:
            messagebox.showerror("صلاحيات", "لا تملك صلاحية الوصول إلى هذا المجلد.")
            return

        self.current_path = path
        self.path_var.set(path)

        if add_history:
            self.history = self.history[: self.history_index + 1]
            self.history.append(path)
            self.history_index = len(self.history) - 1

        self._update_nav_buttons()
        self.tree.delete(*self.tree.get_children())

        dirs, files = [], []
        for name in entries:
            full_path = os.path.join(path, name)
            try:
                if os.path.isdir(full_path):
                    dirs.append(name)
                else:
                    files.append(name)
            except OSError:
                continue

        for name in sorted(dirs, key=str.lower):
            self.tree.insert("", tk.END, values=(f"📁 {name}", "مجلد", ""))

        for name in sorted(files, key=str.lower):
            full_path = os.path.join(path, name)
            ext = os.path.splitext(name)[1].lower() or "ملف"
            try:
                size = self.format_size(os.path.getsize(full_path))
            except OSError:
                size = "-"
            self.tree.insert("", tk.END, values=(f"📄 {name}", ext, size))

        self.status_var.set(f"{len(dirs)} مجلد | {len(files)} ملف")

    def _update_nav_buttons(self):
        self.back_btn.state(["!disabled"] if self.history_index > 0 else ["disabled"])
        self.forward_btn.state(["!disabled"] if self.history_index < len(self.history) - 1 else ["disabled"])

    def go_back(self):
        if self.history_index > 0:
            self.history_index -= 1
            self.navigate_to(self.history[self.history_index], add_history=False)

    def go_forward(self):
        if self.history_index < len(self.history) - 1:
            self.history_index += 1
            self.navigate_to(self.history[self.history_index], add_history=False)

    def go_up(self):
        parent = os.path.dirname(self.current_path)
        if parent and parent != self.current_path:
            self.navigate_to(parent, add_history=True)

    def refresh(self):
        self.navigate_to(self.current_path, add_history=False)

    def _get_selected_path(self):
        selected = self.tree.selection()
        if not selected:
            return None
        display_name = self.tree.item(selected[0], "values")[0]
        raw_name = display_name.split(" ", 1)[1] if " " in display_name else display_name
        return os.path.join(self.current_path, raw_name)

    def on_double_click(self, event=None):
        target = self._get_selected_path()
        if not target:
            return
        if os.path.isdir(target):
            self.navigate_to(target, add_history=True)
        else:
            try:
                os.startfile(target)
            except OSError as e:
                messagebox.showerror("تعذر الفتح", str(e))

    def create_folder(self):
        name = simpledialog.askstring("مجلد جديد", "أدخل اسم المجلد:", parent=self)
        if not name:
            return
        new_dir = os.path.join(self.current_path, name.strip())
        try:
            os.makedirs(new_dir, exist_ok=False)
            self.refresh()
        except Exception as e:
            messagebox.showerror("خطأ", str(e))

    def rename_item(self):
        target = self._get_selected_path()
        if not target:
            return
        old_name = os.path.basename(target)
        new_name = simpledialog.askstring("إعادة تسمية", "الاسم الجديد:", initialvalue=old_name, parent=self)
        if not new_name or new_name == old_name:
            return
        try:
            os.rename(target, os.path.join(self.current_path, new_name.strip()))
            self.refresh()
        except Exception as e:
            messagebox.showerror("خطأ", str(e))

    def set_clipboard(self, mode):
        target = self._get_selected_path()
        if not target:
            return
        self.clipboard_path = target
        self.clipboard_mode = mode
        self.status_var.set(f"تم تحديد ({mode}): {os.path.basename(target)}")

    def paste_item(self):
        if not self.clipboard_path or not os.path.exists(self.clipboard_path):
            return
        dest = os.path.join(self.current_path, os.path.basename(self.clipboard_path))
        try:
            if self.clipboard_mode == "copy":
                if os.path.isdir(self.clipboard_path):
                    shutil.copytree(self.clipboard_path, dest)
                else:
                    shutil.copy2(self.clipboard_path, dest)
            elif self.clipboard_mode == "move":
                shutil.move(self.clipboard_path, dest)
                self.clipboard_path = None
                self.clipboard_mode = None
            self.refresh()
        except Exception as e:
            messagebox.showerror("خطأ في اللصق", str(e))

    def delete_item(self):
        target = self._get_selected_path()
        if not target:
            return
        confirm = messagebox.askyesno("تأكيد الحذف", f"هل تريد حذف:\n{target}؟")
        if not confirm:
            return
        try:
            if os.path.isdir(target):
                shutil.rmtree(target)
            else:
                os.remove(target)
            self.refresh()
        except Exception as e:
            messagebox.showerror("خطأ في الحذف", str(e))


if __name__ == "__main__":
    app = OpenFileManager()
    app.mainloop()
