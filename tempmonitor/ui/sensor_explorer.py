

"""Live hardware sensor explorer with custom sensor categories and CSV export."""
import csv
from .layout import viewport, align_rtl_table
from .design_system import configure_ttk_styles, page_heading
import uuid
import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog, ttk


CATEGORY_KEYS = ("cpu", "gpu", "motherboard", "ram", "storage", "fans", "other")


def build_sensor_explorer(
    parent, *, C, F, sc, tt, rtl, is_rtl, cfg, conv, side_start, side_end
):
    frame = tk.Frame(parent, bg=C["bg"])
    frame.pack(fill="both", expand=True, pady=(sc(12), 0))
    page_heading(
        frame,
        rtl("کاوشگر حسگرها" if is_rtl() else "Sensor explorer"),
        rtl("خوانش زنده و وضعیت حسگرهای سخت‌افزار" if is_rtl() else "Live readings and availability across hardware sensors"),
        C, F, sc, is_rtl(),
    )

    categories = {key: rtl(tt(f"sensor_{key}")) for key in CATEGORY_KEYS}
    category_lookup = {}
    controls = tk.Frame(frame, bg=C["bg"])
    controls.pack(fill="x", pady=(0, sc(10)))
    search_var = tk.StringVar()
    category_var = tk.StringVar(value=rtl(tt("sensor_all")))
    active_var = tk.BooleanVar(value=False)

    search = tk.Entry(
        controls, textvariable=search_var, font=F(9), bg=C["input"],
        fg=C["text"], insertbackground=C["text"], relief="flat",
        highlightthickness=1, highlightbackground=C["border"],
        highlightcolor=C["accent"], justify="right" if is_rtl() else "left",
    )
    search.pack(side=side_start(), fill="x", expand=True, padx=(0, sc(8)))
    search.insert(0, rtl(tt("sensor_search")))
    placeholder = {"active": True}

    def focus_search(_event=None):
        if placeholder["active"]:
            search.delete(0, "end")
            placeholder["active"] = False

    def blur_search(_event=None):
        if not search.get().strip():
            search.insert(0, rtl(tt("sensor_search")))
            placeholder["active"] = True

    search.bind("<FocusIn>", focus_search)
    search.bind("<FocusOut>", blur_search)

    category_box = ttk.Combobox(
        controls, textvariable=category_var, state="readonly", width=19, font=F(9)
    )
    category_box.pack(side=side_start(), padx=(0, sc(8)))
    active_check = tk.Checkbutton(
        controls, text=rtl(tt("sensor_active_only")), variable=active_var,
        font=F(9), bg=C["bg"], fg=C["text"], activebackground=C["bg"],
        activeforeground=C["text"], selectcolor=C["card"], cursor="hand2",
    )
    active_check.pack(side=side_start())
    manage_button = tk.Button(
        controls, text=rtl(tt("sensor_manage_custom")), font=F(9, True),
        bg=C["card2"], fg=C["text"], activebackground=C["hover"],
        activeforeground=C["text"], relief="flat", bd=0,
        padx=sc(10), pady=sc(5), cursor="hand2",
    )
    manage_button.pack(side=side_end(), padx=(sc(8), 0))

    tools = (search, category_box, active_check, manage_button)
    for widget in tools:
        widget.pack_forget()
    search.configure(width=10)

    def arrange(event):
        wide = event.width > sc(220) + sum(w.winfo_reqwidth()+sc(10) for w in tools[1:])
        columns = 4 if wide else 2
        for i, widget in enumerate(tools):
            col = i % columns
            if is_rtl():
                col = columns-1-col
            controls.columnconfigure(i, weight=int(i == (columns-1 if is_rtl() else 0)))
            widget.grid(row=i//columns, column=col, padx=sc(3), pady=sc(3), sticky="ew",
                        ipady=sc(5) if i==0 else 0)
    controls.bind("<Configure>", arrange)
    style = ttk.Style(parent)
    configure_ttk_styles(style, C, F, sc)
    for orientation in ("Horizontal", "Vertical"):
        style.configure(orientation+".TScrollbar", background=C["track"], troughcolor=C["bg"],
                        bordercolor=C["bg"], arrowcolor=C["muted"], lightcolor=C["track"], darkcolor=C["track"])
        style.map(orientation+".TScrollbar", background=[("active", C["muted"])])
    for name in ("Sensor", "Process"):
        style.configure(name+".Treeview.Heading", bordercolor=C["border"],
                        lightcolor=C["card2"], darkcolor=C["card2"])
        style.map(name+".Treeview.Heading", background=[("active", C["hover"])])
    parent.option_add("*TCombobox*Listbox.background", C["input"])
    parent.option_add("*TCombobox*Listbox.foreground", C["text"])
    for name in ("Sensor", "Process"):
        style.configure(name+".Treeview", bordercolor=C["border"], lightcolor=C["border"], darkcolor=C["border"])
    table_wrap = tk.Frame(frame, bg=C["card"], highlightthickness=1,
                          highlightbackground=C["border"])
    table_wrap.pack(fill="both", expand=True)
    columns = ("category", "hardware", "name", "type", "current", "minimum", "maximum")
    headings = {
        "category": tt("sensor_category"), "hardware": tt("sensor_hardware"),
        "name": tt("sensor_name"), "type": tt("sensor_type"),
        "current": tt("sensor_current"), "minimum": tt("sensor_min"),
        "maximum": tt("sensor_max"),
    }
    tree = ttk.Treeview(table_wrap, columns=columns, show="headings",
                        style="Sensor.Treeview", selectmode="browse")
    widths = {"category": 100, "hardware": 150, "name": 190, "type": 90,
              "current": 100, "minimum": 100, "maximum": 100}
    if is_rtl():
        tree.configure(displaycolumns=columns[::-1])
        align_rtl_table(tree)
    tree.tag_configure("alternate", background=C["card2"])
    empty = tk.Label(tree, text=rtl(tt("no_data_yet")), fg=C["muted"], bg=C["card"], font=F(10))
    for col in columns:
        tree.heading(col, text=rtl(headings[col]))
        tree.column(col, width=sc(widths[col]), minwidth=sc(widths[col]), anchor=("e" if is_rtl() else "w") if col in ("hardware", "name") else "center")
    y_scroll = ttk.Scrollbar(table_wrap, orient="vertical", command=tree.yview)
    x_scroll = ttk.Scrollbar(table_wrap, orient="horizontal", command=tree.xview)
    tree.configure(yscrollcommand=y_scroll.set, xscrollcommand=x_scroll.set)
    table_wrap.rowconfigure(0, weight=1)
    table_wrap.columnconfigure(0, weight=1)
    tree.grid(row=0, column=0, sticky="nsew")
    y_scroll.grid(row=0, column=1, sticky="ns")
    x_scroll.grid(row=1, column=0, sticky="ew")

    footer = tk.Frame(frame, bg=C["bg"])
    footer.pack(side="bottom", before=table_wrap, fill="x", pady=(sc(8), 0))
    count_label = tk.Label(footer, text="", font=F(9), fg=C["muted"], bg=C["bg"])
    count_label.pack(side=side_start())
    export_button = tk.Button(
        footer, text=rtl(tt("sensor_export_csv")), font=F(9, True),
        bg=C["accent"], fg=C["on_accent"], activebackground=C["accent_h"],
        activeforeground=C["on_accent"], relief="flat", bd=0,
        padx=sc(14), pady=sc(6), cursor="hand2",
    )
    export_button.pack(side=side_end())

    sensor_data = {}
    visible_ids = set()
    manager = {"window": None}
    manager_refresh = {"callback": None}

    def custom_categories():
        value = cfg.get("custom_sensor_categories", [])
        return value if isinstance(value, list) else []

    def refresh_category_options():
        previous = category_var.get()
        labels = [rtl(tt("sensor_all"))] + list(categories.values())
        lookup = {label: ("builtin", key) for key, label in categories.items()}
        for item in custom_categories():
            label = rtl(tt("sensor_custom_prefix", name=item["name"]))
            labels.append(label)
            lookup[label] = ("custom", item["id"])
        category_lookup.clear()
        category_lookup.update(lookup)
        category_box.configure(values=labels)
        category_var.set(previous if previous in labels else labels[0])

    def format_value(value, unit):
        if value is None:
            return "--"
        try:
            value = float(value)
            if unit == "°C":
                value, unit = conv(value), f"°{cfg.get('unit', 'C')}"
            return f"{value:.1f}".rstrip("0").rstrip(".") + (f" {unit}" if unit else "")
        except (TypeError, ValueError, OverflowError):
            return "--"

    def filtered_sensors():
        query = "" if placeholder["active"] else search_var.get().strip().casefold()
        selected = category_lookup.get(category_var.get())
        selected_custom_ids = None
        if selected and selected[0] == "custom":
            custom = next((x for x in custom_categories() if x["id"] == selected[1]), None)
            selected_custom_ids = set(custom["sensor_ids"]) if custom else set()
        rows = []
        for sensor in sensor_data.values():
            if selected and selected[0] == "builtin" and sensor.get("category") != selected[1]:
                continue
            if selected_custom_ids is not None and sensor.get("id") not in selected_custom_ids:
                continue
            if active_var.get() and sensor.get("value") is None:
                continue
            haystack = " ".join(str(sensor.get(k, "")) for k in
                                 ("name", "hardware_name", "sensor_type", "category")).casefold()
            if query and query not in haystack:
                continue
            rows.append(sensor)
        return rows

    def display_rows():
        nonlocal visible_ids
        rows = filtered_sensors()
        new_ids = set()
        for sensor in rows:
            row_id = sensor["_row_id"]
            new_ids.add(row_id)
            values = (
                categories.get(sensor.get("category"), categories["other"]),
                sensor.get("hardware_name", ""), sensor.get("name", ""),
                sensor.get("sensor_type", ""),
                format_value(sensor.get("value"), sensor.get("unit", "")),
                format_value(sensor.get("minimum"), sensor.get("unit", "")),
                format_value(sensor.get("maximum"), sensor.get("unit", "")),
            )
            if tree.exists(row_id):
                tree.item(row_id, values=values)
            else:
                tree.insert("", "end", iid=row_id, values=values)
        for row_id in visible_ids - new_ids:
            if tree.exists(row_id):
                tree.delete(row_id)
        if new_ids != visible_ids:
            for index, iid in enumerate(tree.get_children()):
                tree.item(iid, tags=("alternate",) if index%2 else ())
        if rows:
            empty.place_forget()
        else:
            empty.configure(text=rtl(("نتیجه‌ای یافت نشد" if is_rtl() else "No matching sensors") if sensor_data else tt("no_data_yet")))
            empty.place(relx=.5, rely=.6, anchor="center")
        export_button.configure(state="normal" if rows else "disabled", disabledforeground=C["muted"],
                                bg=C["accent"] if rows else C["card2"])
        visible_ids = new_ids
        count_label.config(text=rtl(tt("sensor_count", count=len(rows))))

    def persist_categories():
        from ..config.settings import save_config
        save_config()

    def add_sensor_to_category(sensor_id, category_id):
        category = next(
            (item for item in custom_categories() if item["id"] == category_id),
            None,
        )
        if not category or sensor_id in category["sensor_ids"]:
            return
        category["sensor_ids"].append(sensor_id)
        persist_categories()
        refresh_category_options()
        display_rows()
        if previous is not None:
            # Numeric readings change constantly. Only rebuild lists when their labels change.
            fields = ("name", "hardware_name", "sensor_type")
            if previous.keys() != sensor_data.keys() or any(
                old.get(k) != sensor_data[sid].get(k)
                for sid, old in previous.items() for k in fields
            ):
                manager_refresh["callback"]()

    def show_sensor_context_menu(event):
        row_id = tree.identify_row(event.y)
        if not row_id:
            return "break"

        tree.selection_set(row_id)
        sensor = sensor_data.get(row_id)
        if not sensor:
            return "break"

        menu = tk.Menu(
            tree, tearoff=0, bg=C["card"], fg=C["text"],
            activebackground=C["accent"], activeforeground=C["on_accent"],
            relief="flat", bd=0,
        )
        submenu = tk.Menu(
            menu, tearoff=0, bg=C["card"], fg=C["text"],
            activebackground=C["accent"], activeforeground=C["on_accent"],
            relief="flat", bd=0,
        )

        categories_now = custom_categories()
        if categories_now:
            for category in categories_now:
                already_added = sensor["id"] in category["sensor_ids"]
                label = category["name"]
                if already_added:
                    label = f"✓ {label}"
                submenu.add_command(
                    label=rtl(label),
                    state="disabled" if already_added else "normal",
                    command=lambda cid=category["id"], sid=sensor["id"]:
                        add_sensor_to_category(sid, cid),
                )
        else:
            submenu.add_command(
                label=rtl(tt("sensor_custom_no_categories")),
                state="disabled",
            )

        menu.add_cascade(
            label=rtl(tt("sensor_custom_context_add")),
            menu=submenu,
        )
        menu.add_separator()
        menu.add_command(
            label=rtl(tt("sensor_manage_custom")),
            command=open_manager,
        )
        menu.tk_popup(event.x_root, event.y_root)
        return "break"

    tree.bind("<Button-3>", show_sensor_context_menu)

    def update(sensors):
        previous = sensor_data.copy() if manager_refresh["callback"] else None
        sensor_data.clear()
        for index, sensor in enumerate(sensors or []):
            sensor_id = str(sensor.get("id") or f"sensor-{index}")
            row_id = sensor_id if sensor_id not in sensor_data else f"{sensor_id}#{index}"
            item = dict(sensor)
            item["id"] = sensor_id
            item["_row_id"] = row_id
            sensor_data[row_id] = item
        display_rows()
        if previous is not None:
            # Numeric readings change constantly. Only rebuild lists when their labels change.
            fields = ("name", "hardware_name", "sensor_type")
            if previous.keys() != sensor_data.keys() or any(
                old.get(k) != sensor_data[sid].get(k)
                for sid, old in previous.items() for k in fields
            ):
                manager_refresh["callback"]()

    def open_manager():
        if manager["window"] and manager["window"].winfo_exists():
            manager["window"].deiconify()
            manager["window"].lift()
            return
        win = tk.Toplevel(parent)
        manager["window"] = win
        win.title(rtl(tt("sensor_custom_title")))
        win.configure(bg=C["bg"])
        win.transient(parent.winfo_toplevel())
        win.geometry(f"{min(sc(910),win.winfo_screenwidth()-40)}x{min(sc(590),win.winfo_screenheight()-90)}")
        content = viewport(win, C["bg"], sc, 850, 510)
        tk.Label(content, text=rtl(tt("sensor_custom_title")), bg=C["bg"],
                 fg=C["text"], font=F(12, True)).pack(anchor="w", padx=sc(16), pady=sc(14))

        cat_frame = tk.Frame(content, bg=C["bg"])
        cat_frame.pack(fill="x", padx=sc(16), pady=(0, sc(10)))
        category_list = tk.Listbox(
            cat_frame, height=1, exportselection=False, font=F(9),
            bg=C["input"], fg=C["text"], selectbackground=C["accent"],
            selectforeground=C["on_accent"], relief="flat", highlightthickness=1,
            highlightbackground=C["border"],
        )
        category_scroll = ttk.Scrollbar(cat_frame, command=category_list.yview)
        category_scroll.pack(side=side_end(), fill="y")
        category_list.configure(yscrollcommand=category_scroll.set)
        category_list.pack(fill="x")

        body = tk.Frame(content, bg=C["bg"])
        body.pack(fill="both", expand=True, padx=sc(16), pady=(0, sc(10)))
        body.columnconfigure(0, weight=1)
        body.columnconfigure(2, weight=1)
        body.rowconfigure(1, weight=1)
        tk.Label(body, text=rtl(tt("sensor_custom_available")), bg=C["bg"],
                 fg=C["text"], font=F(9, True)).grid(row=0, column=0, sticky="w", pady=(0, sc(5)))
        tk.Label(body, text=rtl(tt("sensor_custom_assigned")), bg=C["bg"],
                 fg=C["text"], font=F(9, True)).grid(row=0, column=2, sticky="w", pady=(0, sc(5)))

        available_frame = tk.Frame(body, bg=C["card"], highlightthickness=1,
                                   highlightbackground=C["border"])
        available_frame.grid(row=1, column=0, sticky="nsew")
        assigned_frame = tk.Frame(body, bg=C["card"], highlightthickness=1,
                                  highlightbackground=C["border"])
        assigned_frame.grid(row=1, column=2, sticky="nsew")
        search_var_manager = tk.StringVar()
        available_search = tk.Entry(
            available_frame, textvariable=search_var_manager, font=F(9),
            bg=C["input"], fg=C["text"], insertbackground=C["text"],
            relief="flat", justify="right" if is_rtl() else "left",
        )
        available_search.pack(fill="x", padx=sc(6), pady=sc(6))
        available_list = tk.Listbox(
            available_frame, selectmode="extended", exportselection=False,
            font=F(9), bg=C["card"], fg=C["text"], selectbackground=C["accent"],
            selectforeground=C["on_accent"], relief="flat", highlightthickness=0,
        )
        available_scroll = ttk.Scrollbar(available_frame, orient="vertical", command=available_list.yview)
        available_list.configure(yscrollcommand=available_scroll.set)
        horizontal = ttk.Scrollbar(available_frame, orient="horizontal", command=available_list.xview)
        available_list.configure(xscrollcommand=horizontal.set, selectbackground=C["accent"], selectforeground=C["on_accent"])
        horizontal.pack(side="bottom", fill="x")
        available_list.pack(side="left", fill="both", expand=True)
        available_scroll.pack(side="right", fill="y")
        assigned_list = tk.Listbox(
            assigned_frame, selectmode="extended", exportselection=False,
            font=F(9), bg=C["card"], fg=C["text"], selectbackground=C["accent"],
            selectforeground=C["on_accent"], relief="flat", highlightthickness=0,
        )
        assigned_scroll = ttk.Scrollbar(assigned_frame, orient="vertical", command=assigned_list.yview)
        assigned_list.configure(yscrollcommand=assigned_scroll.set)
        horizontal = ttk.Scrollbar(assigned_frame, orient="horizontal", command=assigned_list.xview)
        assigned_list.configure(xscrollcommand=horizontal.set, selectbackground=C["accent"], selectforeground=C["on_accent"])
        horizontal.pack(side="bottom", fill="x")
        assigned_list.pack(side="left", fill="both", expand=True)
        assigned_scroll.pack(side="right", fill="y")
        middle = tk.Frame(body, bg=C["bg"])
        middle.grid(row=1, column=1, padx=sc(10))
        available_ids, assigned_ids = [], []

        def selected_category():
            selection = category_list.curselection()
            items = custom_categories()
            return items[selection[0]] if selection and selection[0] < len(items) else None

        def refresh_manager_lists():
            current = selected_category()
            category_list.delete(0, "end")
            for item in custom_categories():
                category_list.insert("end", rtl(item["name"]))
            if current:
                for i, item in enumerate(custom_categories()):
                    if item["id"] == current["id"]:
                        category_list.selection_set(i)
                        break
            category = selected_category()
            assigned = set(category["sensor_ids"]) if category else set()
            query = search_var_manager.get().strip().casefold()
            available_list.delete(0, "end")
            available_ids.clear()
            for sensor in sorted(sensor_data.values(), key=lambda x: (x.get("hardware_name", ""), x.get("name", ""))):
                sid = sensor["id"]
                if sid in assigned:
                    continue
                label = f'{sensor.get("hardware_name", "")} — {sensor.get("name", "")} [{sensor.get("sensor_type", "")}]'
                if query and query not in label.casefold():
                    continue
                available_ids.append(sid)
                available_list.insert("end", label)
            assigned_list.delete(0, "end")
            assigned_ids.clear()
            if category:
                live = {x["id"]: x for x in sensor_data.values()}
                for sid in category["sensor_ids"]:
                    sensor = live.get(sid)
                    if sensor:
                        label = f'{sensor.get("hardware_name", "")} — {sensor.get("name", "")} [{sensor.get("sensor_type", "")}]'
                    else:
                        label = f"{sid} [{tt('sensor_custom_unavailable')}]"
                    assigned_ids.append(sid)
                    assigned_list.insert("end", label)

        def add_selected():
            category = selected_category()
            if not category:
                messagebox.showinfo(tt("sensor_custom_title"), rtl(tt("sensor_custom_empty")), parent=win)
                return
            for index in available_list.curselection():
                sid = available_ids[index]
                if sid not in category["sensor_ids"]:
                    category["sensor_ids"].append(sid)
            persist_categories()
            refresh_category_options()
            refresh_manager_lists()
            display_rows()

        def remove_selected():
            category = selected_category()
            if not category:
                return
            selected = set(assigned_list.curselection())
            if not selected:
                return
            category["sensor_ids"] = [sid for i, sid in enumerate(category["sensor_ids"]) if i not in selected]
            persist_categories()
            refresh_category_options()
            refresh_manager_lists()
            display_rows()

        def create_category():
            name = simpledialog.askstring(tt("sensor_custom_create"), tt("sensor_custom_name"), parent=win)
            if not name or not name.strip():
                return
            name = name.strip()
            if any(x["name"].casefold() == name.casefold() for x in custom_categories()):
                messagebox.showwarning(tt("sensor_custom_title"), rtl(tt("sensor_custom_exists")), parent=win)
                return
            custom_categories().append({"id": uuid.uuid4().hex, "name": name[:60], "sensor_ids": []})
            persist_categories()
            refresh_category_options()
            refresh_manager_lists()
            if custom_categories():
                category_list.selection_set(len(custom_categories()) - 1)
                refresh_manager_lists()

        def rename_category():
            category = selected_category()
            if not category:
                return
            name = simpledialog.askstring(tt("sensor_custom_rename"), tt("sensor_custom_name"),
                                           initialvalue=category["name"], parent=win)
            if not name or not name.strip():
                return
            name = name.strip()
            if any(x["id"] != category["id"] and x["name"].casefold() == name.casefold()
                   for x in custom_categories()):
                messagebox.showwarning(tt("sensor_custom_title"), rtl(tt("sensor_custom_exists")), parent=win)
                return
            category["name"] = name[:60]
            persist_categories()
            refresh_category_options()
            refresh_manager_lists()

        def delete_category():
            category = selected_category()
            if not category:
                return
            if not messagebox.askyesno(tt("sensor_custom_title"), rtl(tt("sensor_custom_confirm_delete")), parent=win):
                return
            cfg["custom_sensor_categories"] = [x for x in custom_categories() if x["id"] != category["id"]]
            persist_categories()
            refresh_category_options()
            refresh_manager_lists()
            display_rows()

        def button(parent_, key, command):
            tk.Button(
                parent_, text=rtl(tt(key)), command=command, font=F(9, True),
                bg=C["card2"], fg=C["text"], activebackground=C["hover"],
                activeforeground=C["text"], relief="flat", bd=0,
                padx=sc(9), pady=sc(5), cursor="hand2",
            ).pack(side="top" if parent_ is middle else side_start(), padx=sc(4), pady=sc(3))

        button(middle, "sensor_custom_add", add_selected)
        button(middle, "sensor_custom_remove", remove_selected)
        footer = tk.Frame(content, bg=C["bg"])
        footer.pack(fill="x", padx=sc(16), pady=(0, sc(14)))
        button(footer, "sensor_custom_create", create_category)
        button(footer, "sensor_custom_rename", rename_category)
        button(footer, "sensor_custom_delete", delete_category)
        def close_manager():
            manager_refresh["callback"] = None
            win.destroy()
        button(footer, "btn_close", close_manager)
        category_list.bind("<<ListboxSelect>>", lambda _e: refresh_manager_lists())
        search_var_manager.trace_add("write", lambda *_: refresh_manager_lists())
        manager_refresh["callback"] = refresh_manager_lists
        win.protocol("WM_DELETE_WINDOW", close_manager)
        refresh_manager_lists()
        return win

    def export_csv():
        rows = filtered_sensors()
        if not rows:
            return
        path = filedialog.asksaveasfilename(
            parent=parent, title=tt("sensor_export_csv"), defaultextension=".csv",
            filetypes=[("CSV files", "*.csv")], initialfile="TempMonitor_Sensors.csv",
        )
        if not path:
            return
        headers = [tt("sensor_category"), tt("sensor_hardware"), tt("sensor_name"),
                   tt("sensor_type"), tt("sensor_current"), tt("sensor_min"), tt("sensor_max")]
        with open(path, "w", newline="", encoding="utf-8-sig") as file:
            writer = csv.writer(file)
            writer.writerow(headers)
            for sensor in rows:
                writer.writerow([
                    categories.get(sensor.get("category"), categories["other"]),
                    sensor.get("hardware_name", ""), sensor.get("name", ""),
                    sensor.get("sensor_type", ""),
                    format_value(sensor.get("value"), sensor.get("unit", "")),
                    format_value(sensor.get("minimum"), sensor.get("unit", "")),
                    format_value(sensor.get("maximum"), sensor.get("unit", "")),
                ])

    search_var.trace_add("write", lambda *_: display_rows())
    category_box.bind("<<ComboboxSelected>>", lambda _e: display_rows())
    active_var.trace_add("write", lambda *_: display_rows())
    def try_export():
        try:
            export_csv()
        except OSError as exc:
            messagebox.showerror(tt("sensor_export_csv"), str(exc), parent=parent)
    export_button.config(command=try_export)
    manage_button.config(command=open_manager)
    refresh_category_options()
    display_rows()
    return update
