"""Tkinter desktop interface for Personal Productivity Manager."""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk
from pathlib import Path

from database import PRIORITIES, TaskDatabase

APP_TITLE = "Personal Productivity Manager"
BG = "#F4F1E9"
PANEL = "#FFFEFA"
INK = "#292D2B"
MUTED = "#737A74"
SAGE = "#718879"


class TaskDialog(tk.Toplevel):
    def __init__(self, parent: "ProductivityApp", title: str, task: dict | None = None):
        super().__init__(parent)
        self.result: dict[str, str] | None = None
        self.title(title)
        self.configure(bg=BG)
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()

        values = task or {}
        self.title_var = tk.StringVar(value=values.get("title", ""))
        self.category_var = tk.StringVar(value=values.get("category", "General"))
        self.priority_var = tk.StringVar(value=values.get("priority", "Medium"))
        self.due_var = tk.StringVar(value=values.get("due_date") or "")

        frame = ttk.Frame(self, padding=20)
        frame.grid(row=0, column=0, sticky="nsew")
        frame.columnconfigure(1, weight=1)

        ttk.Label(frame, text="Task title *").grid(row=0, column=0, sticky="w", pady=6)
        title_entry = ttk.Entry(frame, textvariable=self.title_var, width=38)
        title_entry.grid(row=0, column=1, sticky="ew", pady=6)

        ttk.Label(frame, text="Description").grid(row=1, column=0, sticky="nw", pady=6)
        self.description_text = tk.Text(frame, width=38, height=4, wrap="word", font=("Segoe UI", 10))
        self.description_text.grid(row=1, column=1, sticky="ew", pady=6)
        self.description_text.insert("1.0", values.get("description", ""))

        ttk.Label(frame, text="Category").grid(row=2, column=0, sticky="w", pady=6)
        ttk.Entry(frame, textvariable=self.category_var, width=38).grid(row=2, column=1, sticky="ew", pady=6)

        ttk.Label(frame, text="Priority").grid(row=3, column=0, sticky="w", pady=6)
        ttk.Combobox(frame, textvariable=self.priority_var, values=PRIORITIES,
                     state="readonly", width=35).grid(row=3, column=1, sticky="ew", pady=6)

        ttk.Label(frame, text="Due date (YYYY-MM-DD)").grid(row=4, column=0, sticky="w", pady=6)
        ttk.Entry(frame, textvariable=self.due_var, width=38).grid(row=4, column=1, sticky="ew", pady=6)

        buttons = ttk.Frame(frame)
        buttons.grid(row=5, column=0, columnspan=2, sticky="e", pady=(16, 0))
        ttk.Button(buttons, text="Cancel", command=self.destroy).pack(side="right", padx=(8, 0))
        ttk.Button(buttons, text="Save task", command=self._save).pack(side="right")
        self.bind("<Escape>", lambda _event: self.destroy())
        self.bind("<Control-Return>", lambda _event: self._save())
        title_entry.focus_set()
        self.update_idletasks()
        self.geometry(f"+{parent.winfo_rootx() + 100}+{parent.winfo_rooty() + 70}")

    def _save(self) -> None:
        self.result = {
            "title": self.title_var.get(),
            "description": self.description_text.get("1.0", "end-1c"),
            "category": self.category_var.get(),
            "priority": self.priority_var.get(),
            "due_date": self.due_var.get(),
        }
        self.destroy()


class ProductivityApp(tk.Tk):
    def __init__(self, db_path: str | Path | None = None):
        super().__init__()
        self.title(APP_TITLE)
        self.geometry("1120x800")
        self.minsize(900, 600)
        self.configure(bg=BG)
        self.database = TaskDatabase(db_path) if db_path else TaskDatabase()

        self.status_filter = tk.StringVar(value="All")
        self.category_filter = tk.StringVar(value="All")
        self.priority_filter = tk.StringVar(value="All")
        self.search_var = tk.StringVar()
        self._configure_style()
        self._build_layout()
        self.refresh()

    def _configure_style(self) -> None:
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("TFrame", background=BG)
        style.configure("Panel.TFrame", background=PANEL)
        style.configure("TLabel", background=BG, foreground=INK, font=("Segoe UI", 10))
        style.configure("Title.TLabel", font=("Segoe UI", 23, "bold"), foreground=INK)
        style.configure("Muted.TLabel", foreground=MUTED)
        style.configure("TButton", font=("Segoe UI", 10), padding=(12, 8),
                        foreground=INK, background="#E8E8DF")
        style.configure("Accent.TButton", background=SAGE, foreground="#FFFFFF")
        style.map("Accent.TButton", background=[("active", "#5E7565")])
        style.configure("Treeview", background=PANEL, fieldbackground=PANEL,
                        foreground=INK, rowheight=34, font=("Segoe UI", 10))
        style.configure("Treeview.Heading", background="#E8E8DF", foreground=INK,
                        font=("Segoe UI", 9, "bold"), padding=8)
        style.map("Treeview", background=[("selected", "#DCE6DC")],
                  foreground=[("selected", INK)])

    def _build_layout(self) -> None:
        outer = ttk.Frame(self, padding=(28, 22))
        outer.pack(fill="both", expand=True)

        header = ttk.Frame(outer)
        header.pack(fill="x", pady=(0, 18))
        heading = ttk.Frame(header)
        heading.pack(side="left", fill="x", expand=True)
        ttk.Label(heading, text="Your day, in focus.", style="Title.TLabel").pack(anchor="w")
        ttk.Label(heading, text="A calm space to plan, prioritize, and make progress.",
                  style="Muted.TLabel").pack(anchor="w", pady=(4, 0))
        ttk.Button(header, text="+  Add task", style="Accent.TButton",
                   command=self.add_task).pack(side="right", anchor="center")

        summary = ttk.Frame(outer, style="Panel.TFrame", padding=14)
        summary.pack(fill="x", pady=(0, 16))
        self.summary_labels: dict[str, ttk.Label] = {}
        for key, label in (("total", "TOTAL TASKS"), ("pending", "PENDING"),
                           ("completed", "COMPLETED"), ("overdue", "OVERDUE"),
                           ("completion_rate", "COMPLETION")):
            card = ttk.Frame(summary, style="Panel.TFrame", padding=(10, 4))
            card.pack(side="left", fill="x", expand=True)
            ttk.Label(card, text=label, style="Muted.TLabel").pack(anchor="w")
            value = ttk.Label(card, text="0", font=("Segoe UI", 19, "bold"),
                              background=PANEL, foreground=INK)
            value.pack(anchor="w", pady=(3, 0))
            self.summary_labels[key] = value

        filters = ttk.Frame(outer)
        filters.pack(fill="x", pady=(0, 10))
        ttk.Label(filters, text="Search").pack(side="left", padx=(0, 6))
        search = ttk.Entry(filters, textvariable=self.search_var, width=24)
        search.pack(side="left", padx=(0, 14))
        search.bind("<KeyRelease>", lambda _event: self.refresh_tasks())
        for label, variable, values in (
            ("Status", self.status_filter, ("All", "Pending", "Completed")),
            ("Category", self.category_filter, ("All",)),
            ("Priority", self.priority_filter, ("All", *PRIORITIES)),
        ):
            ttk.Label(filters, text=label).pack(side="left", padx=(0, 5))
            combo = ttk.Combobox(filters, textvariable=variable, values=values,
                                 state="readonly", width=13)
            combo.pack(side="left", padx=(0, 12))
            combo.bind("<<ComboboxSelected>>", lambda _event: self.refresh_tasks())
        ttk.Button(filters, text="Clear filters", command=self.clear_filters).pack(side="right")

        table_frame = ttk.Frame(outer, style="Panel.TFrame", padding=8)
        table_frame.pack(fill="both", expand=True)
        columns = ("title", "category", "priority", "due_date", "status")
        self.tree = ttk.Treeview(table_frame, columns=columns, show="headings", selectmode="browse")
        headings = {"title": "TASK", "category": "CATEGORY", "priority": "PRIORITY",
                    "due_date": "DUE DATE", "status": "STATUS"}
        widths = {"title": 390, "category": 150, "priority": 110, "due_date": 130, "status": 120}
        for column in columns:
            self.tree.heading(column, text=headings[column])
            self.tree.column(column, width=widths[column], anchor="w")
        scrollbar = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        self.tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        self.tree.bind("<Double-1>", lambda _event: self.edit_task())

        actions = ttk.Frame(outer)
        actions.pack(fill="x", pady=(12, 0), side="bottom")
        ttk.Label(actions, text="Select a task to edit or update its status.",
                  style="Muted.TLabel").pack(side="left")
        for label, command in (("Delete", self.delete_task), ("Mark pending", self.mark_pending),
                               ("Complete", self.complete_task), ("Edit", self.edit_task)):
            ttk.Button(actions, text=label, command=command).pack(side="right", padx=(8, 0))

    def refresh(self) -> None:
        self.refresh_categories()
        self.refresh_tasks()
        summary = self.database.get_summary()
        for key, label in self.summary_labels.items():
            value = summary[key]
            label.configure(text=f"{value}%" if key == "completion_rate" else str(value))

    def refresh_categories(self) -> None:
        combo_values = ("All", *self.database.list_categories())
        if self.category_filter.get() not in combo_values:
            self.category_filter.set("All")
        for widget in self.winfo_children():
            self._update_category_combo(widget, combo_values)

    def _update_category_combo(self, widget: tk.Widget, values: tuple[str, ...]) -> None:
        if isinstance(widget, ttk.Combobox) and widget.cget("textvariable") == str(self.category_filter):
            widget.configure(values=values)
        for child in widget.winfo_children():
            self._update_category_combo(child, values)

    def refresh_tasks(self) -> None:
        for item in self.tree.get_children():
            self.tree.delete(item)
        tasks = self.database.list_tasks(
            status=self.status_filter.get(), category=self.category_filter.get(),
            priority=self.priority_filter.get(), search=self.search_var.get(),
        )
        for task in tasks:
            self.tree.insert("", "end", iid=str(task["id"]), values=(
                task["title"], task["category"], task["priority"],
                task["due_date"] or "—", task["status"],
            ))
        summary = self.database.get_summary()
        for key, label in self.summary_labels.items():
            value = summary[key]
            label.configure(text=f"{value}%" if key == "completion_rate" else str(value))

    def _selected_task(self) -> dict | None:
        selection = self.tree.selection()
        if not selection:
            messagebox.showinfo("Select a task", "Please select a task first.", parent=self)
            return None
        return self.database.get_task(int(selection[0]))

    def add_task(self) -> None:
        dialog = TaskDialog(self, "Add a task")
        self.wait_window(dialog)
        if dialog.result is not None:
            try:
                self.database.add_task(dialog.result)
                self.refresh()
            except ValueError as error:
                messagebox.showerror("Invalid task", str(error), parent=self)

    def edit_task(self) -> None:
        task = self._selected_task()
        if not task:
            return
        dialog = TaskDialog(self, "Edit task", task)
        self.wait_window(dialog)
        if dialog.result is not None:
            try:
                self.database.update_task(task["id"], dialog.result)
                self.refresh()
            except ValueError as error:
                messagebox.showerror("Invalid task", str(error), parent=self)

    def complete_task(self) -> None:
        task = self._selected_task()
        if task:
            self.database.set_completed(task["id"], True)
            self.refresh()

    def mark_pending(self) -> None:
        task = self._selected_task()
        if task:
            self.database.set_completed(task["id"], False)
            self.refresh()

    def delete_task(self) -> None:
        task = self._selected_task()
        if task and messagebox.askyesno("Delete task", f"Delete ‘{task['title']}’?", parent=self):
            self.database.delete_task(task["id"])
            self.refresh()

    def clear_filters(self) -> None:
        self.status_filter.set("All")
        self.category_filter.set("All")
        self.priority_filter.set("All")
        self.search_var.set("")
        self.refresh_tasks()


def main() -> None:
    app = ProductivityApp()
    app.mainloop()


if __name__ == "__main__":
    main()
