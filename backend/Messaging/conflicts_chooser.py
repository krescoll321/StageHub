"""StageHub conflict chooser.

Run this file directly to open the date-range and 30-minute conflict picker.
Conflicts are saved to ``stagehub_conflicts.json`` after confirmation.
"""

import calendar
import json
import tkinter as tk
from datetime import date, datetime, timedelta
from pathlib import Path
from tkinter import messagebox, ttk


SAVE_FILE = Path(__file__).with_name("stagehub_conflicts.json")


class ConflictChooser(tk.Tk):
	def __init__(self):
		super().__init__()
		self.title("StageHub - Choose Conflicts")
		self.geometry("900x650")
		self.minsize(760, 560)
		self.selected_date = date.today()
		self.month = self.selected_date.replace(day=1)
		self.conflicts = {}  # date string -> selected time strings
		self.slot_vars = {}
		self._build_ui()
		self._draw_calendar()
		self._show_slots()

	def _build_ui(self):
		controls = ttk.LabelFrame(self, text="Allowed date range")
		controls.pack(fill="x", padx=12, pady=(12, 6))
		self.start_var = tk.StringVar(value=date.today().isoformat())
		self.end_var = tk.StringVar(value=(date.today() + timedelta(days=30)).isoformat())
		ttk.Label(controls, text="Start (YYYY-MM-DD):").pack(side="left", padx=(10, 4), pady=8)
		ttk.Entry(controls, textvariable=self.start_var, width=13).pack(side="left")
		ttk.Label(controls, text="End:").pack(side="left", padx=(14, 4))
		ttk.Entry(controls, textvariable=self.end_var, width=13).pack(side="left")
		ttk.Button(controls, text="Apply range", command=self._draw_calendar).pack(side="left", padx=12)

		body = ttk.Frame(self)
		body.pack(fill="both", expand=True, padx=12, pady=6)
		calendar_box = ttk.LabelFrame(body, text="Select a date")
		calendar_box.pack(side="left", fill="both", expand=True, padx=(0, 8))
		nav = ttk.Frame(calendar_box)
		nav.pack(fill="x", pady=6)
		ttk.Button(nav, text="◀", width=4, command=lambda: self._change_month(-1)).pack(side="left", padx=8)
		self.month_label = ttk.Label(nav, anchor="center")
		self.month_label.pack(side="left", expand=True)
		ttk.Button(nav, text="▶", width=4, command=lambda: self._change_month(1)).pack(side="right", padx=8)
		self.calendar_frame = ttk.Frame(calendar_box)
		self.calendar_frame.pack(fill="both", expand=True, padx=8, pady=4)

		slots_box = ttk.LabelFrame(body, text="Unavailable 30-minute slots")
		slots_box.pack(side="right", fill="both", expand=True)
		self.selected_label = ttk.Label(slots_box, anchor="center")
		self.selected_label.pack(fill="x", pady=8)
		slot_canvas = tk.Canvas(slots_box, highlightthickness=0)
		scrollbar = ttk.Scrollbar(slots_box, orient="vertical", command=slot_canvas.yview)
		self.slot_frame = ttk.Frame(slot_canvas)
		self.slot_frame.bind("<Configure>", lambda _: slot_canvas.configure(scrollregion=slot_canvas.bbox("all")))
		slot_canvas.create_window((0, 0), window=self.slot_frame, anchor="nw")
		slot_canvas.configure(yscrollcommand=scrollbar.set)
		slot_canvas.pack(side="left", fill="both", expand=True, padx=(8, 0))
		scrollbar.pack(side="right", fill="y")

		bottom = ttk.Frame(self)
		bottom.pack(fill="x", padx=12, pady=(4, 12))
		ttk.Button(bottom, text="Submit conflicts", command=self._review).pack(side="right")
		self.status = ttk.Label(bottom, text="Select one or more dates, then choose unavailable times.")
		self.status.pack(side="left")

	def _range(self):
		try:
			start = date.fromisoformat(self.start_var.get().strip())
			end = date.fromisoformat(self.end_var.get().strip())
			if start > end:
				raise ValueError
			return start, end
		except ValueError:
			messagebox.showerror("Invalid range", "Use dates in YYYY-MM-DD format, with start before end.")
			return None

	def _draw_calendar(self):
		if not self._range():
			return
		for child in self.calendar_frame.winfo_children():
			child.destroy()
		self.month_label.config(text=self.month.strftime("%B %Y"))
		for column, name in enumerate(calendar.day_abbr):
			ttk.Label(self.calendar_frame, text=name, anchor="center").grid(row=0, column=column, sticky="nsew", pady=3)
			self.calendar_frame.columnconfigure(column, weight=1)
		start, end = self._range()
		for row, week in enumerate(calendar.monthcalendar(self.month.year, self.month.month), 1):
			self.calendar_frame.rowconfigure(row, weight=1)
			for column, day_number in enumerate(week):
				if not day_number:
					continue
				chosen = date(self.month.year, self.month.month, day_number)
				enabled = start <= chosen <= end
				text = str(day_number) + (" •" if chosen.isoformat() in self.conflicts else "")
				button = ttk.Button(self.calendar_frame, text=text, state="normal" if enabled else "disabled",
									command=lambda d=chosen: self._select_date(d))
				button.grid(row=row, column=column, sticky="nsew", padx=2, pady=2)

	def _change_month(self, offset):
		year = self.month.year + (self.month.month - 1 + offset) // 12
		month = (self.month.month - 1 + offset) % 12 + 1
		self.month = date(year, month, 1)
		self._draw_calendar()

	def _select_date(self, chosen):
		self.selected_date = chosen
		self._show_slots()

	def _show_slots(self):
		for child in self.slot_frame.winfo_children():
			child.destroy()
		key = self.selected_date.isoformat()
		self.selected_label.config(text=self.selected_date.strftime("%A, %B %d, %Y"))
		existing = set(self.conflicts.get(key, []))
		self.slot_vars.clear()
		for index in range(48):
			hour, minute = divmod(index * 30, 60)
			label = f"{hour:02d}:{minute:02d} - {(hour + (minute + 30) // 60) % 24:02d}:{(minute + 30) % 60:02d}"
			var = tk.BooleanVar(value=label in existing)
			self.slot_vars[label] = var
			ttk.Checkbutton(self.slot_frame, text=label, variable=var,
							command=self._store_current_date).grid(row=index // 2, column=index % 2, sticky="w", padx=8, pady=2)

	def _store_current_date(self):
		chosen = [label for label, var in self.slot_vars.items() if var.get()]
		if chosen:
			self.conflicts[self.selected_date.isoformat()] = chosen
		else:
			self.conflicts.pop(self.selected_date.isoformat(), None)
		self._draw_calendar()

	def _review(self):
		self._store_current_date()
		if not self.conflicts:
			messagebox.showinfo("No conflicts", "Choose at least one unavailable time slot first.")
			return
		lines = [f"{day}: {len(slots)} slot(s)" for day, slots in sorted(self.conflicts.items())]
		if messagebox.askyesno("Confirm conflicts", "Finalize these conflicts?\n\n" + "\n".join(lines)):
			data = {"saved_at": datetime.now().isoformat(timespec="seconds"), "conflicts": self.conflicts}
			SAVE_FILE.write_text(json.dumps(data, indent=2), encoding="utf-8")
			self.status.config(text=f"Saved {sum(map(len, self.conflicts.values()))} conflict(s) to {SAVE_FILE.name}.")
			messagebox.showinfo("Saved", "Your conflicts were saved successfully.")


if __name__ == "__main__":
	ConflictChooser().mainloop()
