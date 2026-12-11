import os
import sqlite3
import tkinter as tk
from pathlib import Path
from tkinter import ttk, filedialog, messagebox, simpledialog
from library import Library

folder = Path(os.environ["LOCALAPPDATA"]) / "PardazeshBooks"
folder.mkdir(exist_ok=True)
library = Library(folder / "library.sqlite")
root = tk.Tk()
root.title("کتابخانهٔ انتشارات پردازش")
root.geometry("620x430")
frame = ttk.Frame(root, padding=18)
frame.pack(fill="both", expand=True)
ttk.Label(frame, text="کتاب جاری").pack(anchor="e")
books = ttk.Combobox(frame, state="readonly", justify="right")
books.pack(fill="x")
chapters = tk.Listbox(frame, justify="right")


def refresh(*_):
    chapters.delete(0, "end")
    if books.current() >= 0:
        for i, (filename,) in enumerate(library.chapters(rows[books.current()][0]), 1):
            chapters.insert("end", f"{i}. {filename}")


def reload_books(selected=None):
    global rows
    rows = library.books()
    books["values"] = [title for _, title in rows]
    if rows:
        books.current(next((i for i, row in enumerate(rows) if row[0] == selected), 0))
    refresh()


def new_book():
    title = simpledialog.askstring("کتاب جدید", "نام کتاب", parent=root)
    if title is None:
        return
    try:
        reload_books(library.create_book(title))
    except sqlite3.IntegrityError:
        messagebox.showwarning("کتاب", "این نام قبلاً ثبت شده است.")
    except ValueError as error:
        messagebox.showwarning("کتاب", str(error))


def add_chapter():
    if books.current() < 0:
        messagebox.showinfo("فصل", "ابتدا یک کتاب بسازید.")
        return
    path = filedialog.askopenfilename(filetypes=[("Word", "*.doc *.docx")])
    if path:
        try:
            library.import_chapter(rows[books.current()][0], path)
            refresh()
        except sqlite3.IntegrityError:
            messagebox.showwarning("فصل", "همین فایل قبلاً در این کتاب ثبت شده است.")
        except (ValueError, OSError) as error:
            messagebox.showerror("فصل", str(error))


def export_selected():
    import subprocess
    import tempfile
    selected=chapters.curselection()
    if not selected or books.current()<0:
        messagebox.showinfo("خروجی", "ابتدا فصل موردنظر را انتخاب کنید.")
        return
    parent=filedialog.askdirectory(title="پوشهٔ ذخیرهٔ نسخهٔ جدید")
    if not parent:
        return
    row=library.db.execute(
        "SELECT filename,original FROM chapters WHERE book=? ORDER BY id LIMIT 1 OFFSET ?",
        (rows[books.current()][0],selected[0])).fetchone()
    runtime=Path.home()/".cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe"
    try:
        with tempfile.TemporaryDirectory() as tmp:
            src=Path(tmp)/Path(row[0]).name
            src.write_bytes(row[1])
            dest=Path(tempfile.mkdtemp(prefix=src.stem+"-",dir=parent))
            result=subprocess.run([str(runtime),str(Path(__file__).with_name("export_chapter.py")),str(src),str(dest)],
                capture_output=True,encoding="utf-8",env={**os.environ,"PYTHONIOENCODING":"utf-8"},
                creationflags=subprocess.CREATE_NO_WINDOW)
            if result.returncode:
                if not any(dest.iterdir()):
                    dest.rmdir()
                raise ValueError(result.stderr.strip())
            os.startfile(dest/"chapter.pdf")
    except (ValueError,OSError) as exc:
        messagebox.showerror("بررسی فصل",str(exc))

books.bind("<<ComboboxSelected>>", refresh)
ttk.Button(frame, text="ساخت کتاب", command=new_book).pack(anchor="e", pady=6)
ttk.Label(frame, text="فایل فصل‌ها به ترتیب ورود").pack(anchor="e")
chapters.pack(fill="both", expand=True)
ttk.Button(frame, text="افزودن فایل فصل", command=add_chapter).pack(anchor="e", pady=6)
ttk.Button(frame,text="ساخت Word و نمایش PDF فصل",command=export_selected).pack(anchor="e")
reload_books()
root.mainloop()
