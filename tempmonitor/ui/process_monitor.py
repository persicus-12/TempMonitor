

"""Process resource monitoring tab with executable details."""

import tkinter as tk
from tkinter import ttk
from .layout import viewport, align_rtl_table
from .design_system import configure_ttk_styles, page_heading


def format_rate(value):
    if value is None:
        return "--"

    for unit in ("B/s", "KB/s", "MB/s", "GB/s"):
        if value < 1024:
            return (
                f"{value:.0f} {unit}"
                if unit == "B/s"
                else f"{value:.1f} {unit}"
            )
        value /= 1024

    return f"{value:.2f} GB/s"


def build_process_monitor(
    parent,
    C,
    F,
    sc,
    rtl,
    is_rtl,
    side_start,
    state,
    state_lock,
):
    """Build process tables and return their UI update function."""

    bg = C["bg"]
    card_bg = C["card"]
    text = C["text"]
    muted = C["muted"]

    outer = tk.Frame(parent, bg=bg)
    outer.pack(fill="both", expand=True, padx=sc(10), pady=sc(10))
    page_heading(
        outer,
        rtl("پایش پردازش‌ها" if is_rtl() else "Process monitor"),
        rtl("مصرف منابع و فعالیت برنامه‌ها" if is_rtl() else "Live resource usage and application activity"),
        C, F, sc, is_rtl(),
    )

    summary = tk.Frame(outer, bg=card_bg, highlightthickness=1,
                       highlightbackground=C["border"])
    summary.pack(fill="x", pady=(0, sc(8)))

    process_count = tk.Label(
        summary,
        text=rtl("پردازش‌ها" if is_rtl() else "Processes") + " —",
        font=F(10, True),
        fg=text,
        bg=card_bg,
        padx=sc(12),
        pady=sc(8),
    )
    process_count.pack(side=side_start())

    network_label = tk.Label(
        summary,
        text="Network: --",
        font=F(9),
        fg=muted,
        bg=card_bg,
        padx=sc(12),
        pady=sc(8),
    )
    network_label.pack(side=side_start())

    gpu_label = tk.Label(
        summary,
        text="GPU: --",
        font=F(9),
        fg=muted,
        bg=card_bg,
        padx=sc(12),
        pady=sc(8),
    )
    gpu_label.pack(side=side_start())
    labels = (process_count, network_label, gpu_label)
    for label in labels:
        label.pack_forget()

    def arrange(event=None):
        wide = summary.winfo_width() >= sum(w.winfo_reqwidth() for w in labels)+sc(50)
        for i, label in enumerate(labels):
            summary.columnconfigure(i, weight=int(wide or i==0))
            label.grid(row=0 if wide else i, column=(2-i if is_rtl() else i) if wide else 0, sticky="ew")
    summary.bind("<Configure>", arrange)

    search_frame = tk.Frame(outer, bg=card_bg)
    search_frame.pack(fill="x", pady=(0, sc(8)))

    search_label = tk.Label(
        search_frame,
        text=rtl("جستجوی پردازش" if is_rtl() else "Search processes"),
        font=F(9, True),
        fg=text,
        bg=card_bg,
        padx=sc(10),
    )
    search_label.pack(side=side_start())

    search_var = tk.StringVar(master=parent)
    search_entry = tk.Entry(
        search_frame,
        textvariable=search_var, width=8, justify="right" if is_rtl() else "left",
        font=F(9),
        bg=C["card2"],
        fg=text,
        insertbackground=text,
        relief="flat",
        highlightthickness=1,
        highlightbackground=C["border"],
        highlightcolor=C["accent"],
    )
    search_entry.pack(
        side=side_start(),
        fill="x",
        expand=True,
        padx=(sc(4), sc(8)),
        ipady=sc(5),
    )

    clear_search = tk.Button(
        search_frame,
        text=rtl("پاک کردن" if is_rtl() else "Clear"),
        command=lambda: search_var.set(""),
        font=F(8),
        fg=text,
        bg=C["card2"],
        activeforeground=C["on_accent"], bd=0,
        activebackground=C["accent"],
        relief="flat",
        padx=sc(10),
        pady=sc(4),
        cursor="hand2",
    )
    clear_search.pack(side=side_start())

    hint = tk.Label(
        outer,
        text=rtl("برای جزئیات روی پردازش دوبار کلیک کنید" if is_rtl() else "Double-click a process to view its details"),
        font=F(8),
        fg=muted,
        bg=bg,
        anchor="e" if is_rtl() else "w",
    )
    hint.pack(fill="x", pady=(0, sc(5)))

    style = ttk.Style(parent)
    configure_ttk_styles(style, C, F, sc)

    tables = {}
    process_lookup = {}
    latest_data = None
    last_rendered_timestamp = None

    security_colors = {
        "Normal": C["good"],
        "Unverified": C["warn"],
        "Suspicious": C["bad"],
    }

    def show_details(event):
        tree = event.widget
        selected = tree.selection()

        if not selected:
            return

        values = tree.item(selected[0], "values")
        if len(values) < 2:
            return

        try:
            pid = int(values[1])
        except (ValueError, TypeError):
            return

        process = process_lookup.get(pid)
        if not process:
            return

        details = tk.Toplevel(parent.winfo_toplevel())
        details.title(f"Process details — {process['name']}")
        details.geometry(f"{min(sc(800),details.winfo_screenwidth()-40)}x{min(sc(540),details.winfo_screenheight()-90)}")
        details.minsize(500, 340)
        details.configure(bg=bg)

        container = viewport(details, card_bg, sc, 760, 500)


        fields = [
            ("Process", process.get("name")),
            ("PID", process.get("pid")),
            ("Executable path", process.get("exe_path")),
            ("Publisher", process.get("publisher")),
            ("Digital signature", process.get("signature_status")),
            ("Security assessment", process.get("risk_level", "Unverified")),
            (
                "Warning indicators",
                " | ".join(process.get("risk_reasons", [])),
            ),
        ]

        risk = process.get("risk_level", "Unverified")
        risk_colors = {
            "Normal": C["good"],
            "Unverified": C["warn"],
            "Suspicious": C["bad"],
        }
        risk_color = risk_colors.get(risk, muted)

        field_names = {"Process":"پردازش", "Executable path":"مسیر فایل", "Publisher":"ناشر",
                       "Digital signature":"امضای دیجیتال", "Security assessment":"ارزیابی امنیتی",
                       "Warning indicators":"نشانه‌های هشدار"}
        for label, value in fields:
            row = tk.Frame(container, bg=card_bg)
            row.pack(fill="x", padx=sc(10), pady=sc(7))

            tk.Label(
                row,
                text=rtl(field_names.get(label, label) if is_rtl() else label),
                font=F(9, True),
                fg=text,
                bg=card_bg,
                width=19,
                anchor="e" if is_rtl() else "w",
            ).pack(side=side_start())

            display_color = (
                risk_color if label == "Security assessment" else muted
            )

            tk.Label(
                row,
                text=str(value if value not in (None, "") else "--"),
                font=F(9, label == "Security assessment"),
                fg=display_color,
                bg=card_bg,
                anchor="e" if is_rtl() else "w",
                justify="left",
                wraplength=sc(480),
            ).pack(
                side=side_start(),
                fill="x",
                expand=True,
                padx=sc(8),
            )

        status = process.get("signature_status", "Unknown")

        if status == "Valid":
            status_note = "The digital signature is valid."
        elif status == "NotSigned":
            status_note = (
                "This file does not have a digital signature; "
                "this alone does not indicate malware."
            )
        elif status == "Unavailable":
            status_note = "The file signature could not be checked."
        else:
            status_note = "The signature status requires further review."

        tk.Label(
            container,
            text=rtl({"Valid":"امضای دیجیتال معتبر است.", "NotSigned":"فایل امضا ندارد. این امر به تنهایی نشانه بدافزار نیست.",
                      "Unavailable":"بررسی امضا ممکن نبود."}.get(status,"امضا نیاز به بررسی بیشتر دارد.") if is_rtl() else status_note),
            font=F(9),
            fg=muted,
            bg=card_bg,
            anchor="e" if is_rtl() else "w",
            justify="left",
            wraplength=sc(650),
        ).pack(fill="x", padx=sc(10), pady=(sc(8), sc(4)))

        tk.Label(
            container,
            text=rtl(
                "این ارزیابی قطعی نیست و تنها بر اساس چند نشانه انجام شده است." if is_rtl() else
                "This assessment is based on a few basic indicators and "
                "does not constitute a definitive malware detection."
            ),
            font=F(8),
            fg=muted,
            bg=card_bg,
            anchor="e" if is_rtl() else "w",
            justify="left",
            wraplength=sc(650),
        ).pack(fill="x", padx=sc(10), pady=(sc(4), sc(8)))

    def create_table(key, title, columns):
        section = tk.Frame(outer, bg=card_bg)
        section.pack(fill="both", expand=True, pady=(0, sc(8)))

        if is_rtl():
            title = {"cpu":"۶ پردازش برتر پردازنده", "memory":"۶ پردازش برتر حافظه", "disk":"۶ پردازش برتر دیسک"}[key]
        heading = tk.Label(
            section,
            text=rtl(title),
            font=F(10, True),
            fg=text,
            bg=card_bg,
            anchor="e" if is_rtl() else "w",
            padx=sc(10),
            pady=sc(6),
        )
        heading.pack(fill="x")

        tree = ttk.Treeview(
            section,
            columns=columns,
            show="headings",
            height=6,
            style="Process.Treeview",
        )

        headings = {
            "name": "Process",
            "pid": "PID",
            "cpu": "CPU %",
            "memory": "Memory",
            "disk": "Disk I/O",
            "security": "Security",
        }

        widths = {
            "name": 220,
            "pid": 65,
            "cpu": 85,
            "memory": 105,
            "disk": 120,
            "security": 105,
        }

        if is_rtl():
            tree.configure(displaycolumns=columns[::-1])
            align_rtl_table(tree)
            headings.update(name="پردازش", memory="حافظه", security="امنیت", disk="دیسک")
        for column in columns:
            tree.heading(column, text=rtl(headings.get(column, column)))
            tree.column(
                column,
                width=sc(widths.get(column, 100)),
                minwidth=sc(155 if column=="name" else widths[column]),
                anchor=("e" if is_rtl() else "w") if column=="name" else "center",
                stretch=column == "name",
            )

        tree.tag_configure("Normal", foreground=security_colors["Normal"])
        tree.tag_configure("Unverified", foreground=security_colors["Unverified"])
        tree.tag_configure("Suspicious", foreground=security_colors["Suspicious"])
        tree.tag_configure("Unknown", foreground=muted)

        scrollbar = ttk.Scrollbar(section, orient="horizontal", command=tree.xview)
        scrollbar.pack(side="bottom", fill="x", padx=sc(8))
        tree.configure(xscrollcommand=scrollbar.set)
        tree.tag_configure("alternate", background=C["card2"])
        tree.bind("<Return>", show_details)
        tree.pack(fill="both", expand=True, padx=sc(8), pady=(0, sc(8)))
        tree.bind("<Double-1>", show_details)
        tables[key] = tree

    create_table(
        "cpu", "Top 6 CPU",
        ("name", "pid", "cpu", "security"),
    )
    create_table(
        "memory", "Top 6 RAM",
        ("name", "pid", "memory", "security"),
    )
    create_table(
        "disk", "Top 6 Disk I/O",
        ("name", "pid", "disk", "security"),
    )

    table_config = {
        "cpu": ("cpu_percent", "cpu_percent", lambda value: "--" if value is None else f"{value:.1f}%"),
        "memory": ("memory_bytes", "memory_mb", lambda value: "--" if value is None else f"{value:.1f} MB"),
        "disk": ("disk_bytes_sec", "disk_bytes_sec", format_rate),
    }
    source_keys = {
        "cpu": "top_cpu",
        "memory": "top_memory",
        "disk": "top_disk",
    }

    def update_table(key, items, value_key, formatter):
        tree = tables[key]
        desired = set()
        rows = list(items or [])

        if not rows:
            empty_id = f"__empty_{key}__"
            desired.add(empty_id)
            values = (rtl("بدون نتیجه" if is_rtl() else "No results"),)
            if tree.exists(empty_id):
                tree.item(empty_id, values=values, tags=("Unknown",))
            else:
                tree.insert("", "end", iid=empty_id, values=values, tags=("Unknown",))

        for index, item in enumerate(rows):
            iid = str(item["pid"])
            desired.add(iid)
            value = item.get(value_key)
            risk = item.get("risk_level", "Unverified")
            if risk not in security_colors:
                risk = "Unverified"

            values = (
                item.get("name", "Unknown"),
                item.get("pid", "--"),
                formatter(value),
                risk,
            )
            tags = (risk, "alternate") if index % 2 else (risk,)
            if tree.exists(iid):
                # Updating only changed rows avoids destroying selection/focus and
                # reduces Tk widget churn on frequent process refreshes.
                if tree.item(iid, "values") != values or tree.item(iid, "tags") != tags:
                    tree.item(iid, values=values, tags=tags)
            else:
                tree.insert("", "end", iid=iid, values=values, tags=tags)
            tree.move(iid, "", index)

        for iid in tree.get_children():
            if iid not in desired:
                tree.delete(iid)

    def render_tables(data):
        query = search_var.get().strip().casefold()
        all_processes = data.get("processes", [])

        for key, (sort_key, value_key, formatter) in table_config.items():
            if query:
                matches = [
                    item for item in all_processes
                    if query in str(item.get("name", "")).casefold()
                    or query in str(item.get("pid", "")).casefold()
                ]
                matches.sort(
                    key=lambda item: (
                        item.get(sort_key) is not None,
                        item.get(sort_key) or 0,
                    ),
                    reverse=True,
                )
                items = matches[:6]
            else:
                items = data.get(source_keys[key], [])

            update_table(key, items, value_key, formatter)

    def on_search_change(*_):
        if latest_data is not None:
            render_tables(latest_data)

    search_var.trace_add("write", on_search_change)

    def update():
        nonlocal latest_data, last_rendered_timestamp

        with state_lock:
            data = state.get("process")

        if not data:
            return

        latest_data = data

        process_lookup.clear()
        process_lookup.update({
            item["pid"]: item
            for item in data.get("processes", [])
        })

        process_count.config(
            text=(
                f"Processes: {data.get('process_count', '--')}"
                if not is_rtl()
                else rtl(f"پردازش‌ها: {data.get('process_count', '--')}")
            )
        )

        network = data.get("network", {})
        download = format_rate(network.get("download_bytes_sec"))
        upload = format_rate(network.get("upload_bytes_sec"))

        network_label.config(
            text=(rtl("شبکه") if is_rtl() else "Network") + f"  ↓ {download}  ↑ {upload}"
        )

        gpu = data.get("gpu", {})
        if gpu.get("available"):
            gpu_text = (
                f"GPU: {gpu.get('utilization', '--')}%  ·  "
                f"{gpu.get('memory_used_mb', '--')}/"
                f"{gpu.get('memory_total_mb', '--')} MB"
            )
        else:
            gpu_text = rtl("گرافیک در دسترس نیست") if is_rtl() else "GPU: Unavailable"

        gpu_label.config(text=gpu_text)

        arrange()
        sample_key = data.get("timestamp", id(data))
        if sample_key != last_rendered_timestamp:
            render_tables(data)
            last_rendered_timestamp = sample_key

    return update
