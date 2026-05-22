import os
import glob
import sys
import threading
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext

from main import decrypt_xm_file


class XMDecryptGUI:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("喜马拉雅XM文件解密工具")
        self.root.geometry("700x620")
        self.root.resizable(True, True)
        self.root.minsize(600, 500)

        self.mode = tk.StringVar(value="single")
        self.output_path = tk.StringVar(value="./output")
        self.files_to_decrypt = []
        self.is_running = False

        self._build_ui()
        self._center_window()

    def _center_window(self):
        self.root.update_idletasks()
        w = self.root.winfo_width()
        h = self.root.winfo_height()
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        x = (sw - w) // 2
        y = (sh - h) // 2
        self.root.geometry(f"+{x}+{y}")

    def _build_ui(self):
        style = ttk.Style()
        style.theme_use("clam")

        main_frame = ttk.Frame(self.root, padding="15")
        main_frame.pack(fill=tk.BOTH, expand=True)

        title_label = ttk.Label(
            main_frame,
            text="喜马拉雅 XM 文件解密工具",
            font=("Microsoft YaHei", 18, "bold")
        )
        title_label.pack(pady=(0, 5))

        subtitle_label = ttk.Label(
            main_frame,
            text="本工具仅供学习交流使用，严禁用于商业用途",
            font=("Microsoft YaHei", 9),
            foreground="#888"
        )
        subtitle_label.pack(pady=(0, 15))

        separator = ttk.Separator(main_frame, orient=tk.HORIZONTAL)
        separator.pack(fill=tk.X, pady=(0, 15))

        mode_frame = ttk.LabelFrame(main_frame, text="解密模式", padding="10")
        mode_frame.pack(fill=tk.X, pady=(0, 10))

        ttk.Radiobutton(
            mode_frame, text="解密单个文件", variable=self.mode, value="single",
            command=self._on_mode_change
        ).pack(side=tk.LEFT, padx=(0, 20))
        ttk.Radiobutton(
            mode_frame, text="批量解密文件夹", variable=self.mode, value="batch",
            command=self._on_mode_change
        ).pack(side=tk.LEFT)

        file_frame = ttk.LabelFrame(main_frame, text="源文件选择", padding="10")
        file_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 10))

        file_select_row = ttk.Frame(file_frame)
        file_select_row.pack(fill=tk.X, pady=(0, 8))

        self.file_label_var = tk.StringVar(value="尚未选择文件")
        ttk.Label(file_select_row, textvariable=self.file_label_var, foreground="#666").pack(
            side=tk.LEFT, fill=tk.X, expand=True
        )

        self.select_btn = ttk.Button(file_select_row, text="选择文件", command=self._select_file)
        self.select_btn.pack(side=tk.RIGHT, padx=(10, 0))

        self.clear_files_btn = ttk.Button(
            file_select_row, text="清空列表", command=self._clear_files
        )
        self.clear_files_btn.pack(side=tk.RIGHT)

        self.file_listbox = tk.Listbox(
            file_frame, height=6, selectmode=tk.EXTENDED,
            bg="#fafafa", relief=tk.SOLID, borderwidth=1
        )
        self.file_listbox.pack(fill=tk.BOTH, expand=True)

        self.file_scrollbar = ttk.Scrollbar(self.file_listbox, orient=tk.VERTICAL)
        self.file_listbox.configure(yscrollcommand=self.file_scrollbar.set)
        self.file_scrollbar.config(command=self.file_listbox.yview)
        self.file_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        output_frame = ttk.LabelFrame(main_frame, text="输出设置", padding="10")
        output_frame.pack(fill=tk.X, pady=(0, 10))

        output_row = ttk.Frame(output_frame)
        output_row.pack(fill=tk.X)

        self.output_label_var = tk.StringVar(value="./output")
        ttk.Label(output_row, textvariable=self.output_label_var, foreground="#666").pack(
            side=tk.LEFT, fill=tk.X, expand=True
        )
        ttk.Button(output_row, text="选择输出目录", command=self._select_output).pack(
            side=tk.RIGHT
        )

        progress_frame = ttk.LabelFrame(main_frame, text="进度", padding="10")
        progress_frame.pack(fill=tk.X, pady=(0, 10))

        self.progress_var = tk.DoubleVar(value=0)
        self.progress_bar = ttk.Progressbar(
            progress_frame, variable=self.progress_var, mode="determinate", length=100
        )
        self.progress_bar.pack(fill=tk.X, pady=(0, 5))

        self.status_var = tk.StringVar(value="就绪")
        ttk.Label(progress_frame, textvariable=self.status_var, foreground="#444").pack(
            anchor=tk.W
        )

        control_frame = ttk.Frame(main_frame)
        control_frame.pack(fill=tk.X, pady=(0, 10))

        self.start_btn = ttk.Button(
            control_frame, text="开始解密", command=self._start_decrypt, width=15
        )
        self.start_btn.pack(side=tk.LEFT, padx=(0, 10))

        self.stop_btn = ttk.Button(
            control_frame, text="停止", command=self._stop_decrypt, width=10, state=tk.DISABLED
        )
        self.stop_btn.pack(side=tk.LEFT)

        log_frame = ttk.LabelFrame(main_frame, text="日志", padding="5")
        log_frame.pack(fill=tk.BOTH, expand=True)

        self.log_area = scrolledtext.ScrolledText(
            log_frame, height=8, state=tk.DISABLED,
            bg="#fafafa", font=("Consolas", 9), relief=tk.SOLID, borderwidth=1
        )
        self.log_area.pack(fill=tk.BOTH, expand=True)

    def _log(self, message):
        self.log_area.configure(state=tk.NORMAL)
        self.log_area.insert(tk.END, message + "\n")
        self.log_area.see(tk.END)
        self.log_area.configure(state=tk.DISABLED)
        self.root.update_idletasks()

    def _on_mode_change(self):
        self._clear_files()
        if self.mode.get() == "single":
            self.select_btn.configure(text="选择文件")
        else:
            self.select_btn.configure(text="选择文件夹")

    def _select_file(self):
        if self.mode.get() == "single":
            file_path = filedialog.askopenfilename(
                title="选择XM文件",
                filetypes=[("XM文件", "*.xm"), ("所有文件", "*.*")]
            )
            if file_path:
                self.files_to_decrypt = [file_path]
                self._refresh_file_list()
        else:
            dir_path = filedialog.askdirectory(title="选择包含XM文件的文件夹")
            if dir_path:
                found = glob.glob(os.path.join(dir_path, "*.xm"))
                if not found:
                    messagebox.showwarning("提示", "所选文件夹中未找到 .xm 文件")
                    return
                self.files_to_decrypt = sorted(found)
                self._refresh_file_list()

    def _refresh_file_list(self):
        self.file_listbox.delete(0, tk.END)
        for f in self.files_to_decrypt:
            self.file_listbox.insert(tk.END, os.path.basename(f))
        count = len(self.files_to_decrypt)
        if count == 0:
            self.file_label_var.set("尚未选择文件")
        else:
            self.file_label_var.set(f"已选择 {count} 个文件")

    def _clear_files(self):
        self.files_to_decrypt = []
        self.file_listbox.delete(0, tk.END)
        self.file_label_var.set("尚未选择文件")

    def _select_output(self):
        dir_path = filedialog.askdirectory(title="选择输出目录")
        if dir_path:
            self.output_path.set(dir_path)
            self.output_label_var.set(dir_path)

    def _set_ui_state(self, running):
        self.is_running = running
        state = tk.DISABLED if running else tk.NORMAL
        self.start_btn.configure(state=state)
        self.stop_btn.configure(state=tk.NORMAL if running else tk.DISABLED)
        self.select_btn.configure(state=state)
        self.clear_files_btn.configure(state=state)
        for child in self.root.winfo_children():
            if isinstance(child, ttk.Radiobutton):
                child.configure(state=state)

    def _start_decrypt(self):
        if not self.files_to_decrypt:
            messagebox.showwarning("提示", "请先选择要解密的文件")
            return

        output = self.output_path.get()
        if not os.path.exists(output):
            os.makedirs(output, exist_ok=True)

        self._set_ui_state(True)
        self.log_area.configure(state=tk.NORMAL)
        self.log_area.delete(1.0, tk.END)
        self.log_area.configure(state=tk.DISABLED)

        self.progress_var.set(0)
        self.status_var.set("正在解密...")

        self._log("=" * 50)
        self._log("开始解密任务")
        self._log(f"文件数量: {len(self.files_to_decrypt)}")
        self._log(f"输出目录: {output}")
        self._log("=" * 50)

        thread = threading.Thread(
            target=self._run_decrypt, args=(list(self.files_to_decrypt), output),
            daemon=True
        )
        thread.start()

    def _stop_decrypt(self):
        self._cancel_requested = True
        self.status_var.set("正在停止...")

    def _run_decrypt(self, files, output_path):
        self._cancel_requested = False
        total = len(files)
        success = 0
        failed = 0
        skipped = 0

        for i, file_path in enumerate(files):
            if self._cancel_requested:
                self.root.after(0, lambda: self.status_var.set("已停止"))
                self.root.after(0, lambda: self._log("用户取消了操作"))
                skipped = total - i
                break

            filename = os.path.basename(file_path)
            self.root.after(0, lambda f=filename: self.status_var.set(f"正在处理: {f}"))
            self.root.after(0, lambda f=file_path: self._log(f"正在解密: {os.path.basename(f)}"))

            try:
                decrypt_xm_file(file_path, output_path)
                success += 1
                self.root.after(0, lambda f=filename: self._log(f"  [成功] {f}"))
            except Exception as e:
                failed += 1
                self.root.after(0, lambda f=filename, err=str(e): self._log(f"  [失败] {f} - {err}"))

            progress_pct = (i + 1) / total * 100
            self.root.after(0, lambda p=progress_pct: self.progress_var.set(p))

        summary = f"\n解密完成 - 成功: {success}, 失败: {failed}"
        if skipped:
            summary += f", 跳过: {skipped}"
        self.root.after(0, lambda s=summary: self._log(s))
        self.root.after(0, lambda s=summary: self.status_var.set(s))
        self.root.after(0, lambda: self._set_ui_state(False))

        if success > 0:
            out_dir = output_path if output_path.startswith("/") or output_path.startswith(
                ".") else f"./{output_path}"
            self.root.after(0, lambda: messagebox.showinfo(
                "完成", f"解密完成！\n成功: {success}\n失败: {failed}"
                f"{' 跳过: ' + str(skipped) if skipped else ''}\n\n文件保存在: {out_dir}"
            ))

    def run(self):
        self.root.mainloop()


if __name__ == "__main__":
    app = XMDecryptGUI()
    app.run()