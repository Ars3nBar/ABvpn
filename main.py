import socket
import threading
import time
import re
from concurrent.futures import ThreadPoolExecutor, as_completed
import flet as ft
import requests

SOURCES = [
    "https://githubusercontent.com",
    "https://githubusercontent.com",
    "https://githubusercontent.com",
]

TG_URL = "https://t.me"
TT_URL = "https://tiktok.com"

THEMES = {
    "Cyber Blue": {"primary": "#38BDF8", "secondary": "#818CF8", "bg": "#060913", "card": "#0F172A"},
    "Neon Purple": {"primary": "#C084FC", "secondary": "#F472B6", "bg": "#0A0612", "card": "#160E26"},
    "Matrix Green": {"primary": "#34D399", "secondary": "#2DD4BF", "bg": "#050908", "card": "#0D1614"},
    "Crimson Red": {"primary": "#F87171", "secondary": "#FB8B85", "bg": "#0F0608", "card": "#1C0D11"},
}


def parse_node(uri: str):
    try:
        proto = uri.split("://", 1)[0].upper()
        remark = "Global Node"
        if "#" in uri:
            remark = requests.utils.unquote(uri.split("#", 1)[1]).strip()
            remark = re.sub(r'[\x00-\x1f]', '', remark)[:24] or "Global Node"
        if "@" in uri:
            after_at = uri.split("@", 1)[1]
            host_port = after_at.split("?", 1)[0].split("#", 1)[0]
            if ":" in host_port:
                host, port = host_port.rsplit(":", 1)
                return proto, host.strip("[]"), int(port), remark
    except Exception:
        pass
    return None, None, None, None


def check_ping(host: str, port: int, timeout: float = 1.2):
    start = time.time()
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return int((time.time() - start) * 1000)
    except Exception:
        return None


def main(page: ft.Page):
    state = {
        "theme": "Cyber Blue",
        "filter": "ALL",
        "selected_uri": "",
        "nodes": [],
        "scanning": False,
    }

    th = THEMES[state["theme"]]
    page.title = "ABvpn 2.1"
    page.theme_mode = ft.ThemeMode.DARK
    page.bgcolor = th["bg"]
    page.window.width = 440
    page.window.height = 800
    page.padding = 0

    # --- КАСТОМНЫЙ ЭКРАН ЗАГРУЗКИ (SPLASH SCREEN) ---
    splash_bar = ft.ProgressBar(width=240, height=6, border_radius=4, color=th["primary"], bgcolor="#1E293B", value=0.05)
    splash_percent = ft.Text("5%", size=12, weight=ft.FontWeight.BOLD, color=th["primary"])
    splash_step = ft.Text("Инициализация крипто-ядра ABvpn...", size=12, color="#94A3B8")

    splash_inner = ft.Container(
        content=ft.Icon(ft.Icons.SHIELD_MOON_ROUNDED, color=th["primary"], size=58),
        width=112,
        height=112,
        border_radius=56,
        bgcolor=th["card"],
        border=ft.border.all(2.5, th["primary"]),
        alignment=ft.alignment.center,
        shadow=ft.BoxShadow(blur_radius=32, color=th["primary"] + "88"),
    )

    splash_outer = ft.Container(
        content=splash_inner,
        width=144,
        height=144,
        border_radius=72,
        border=ft.border.all(1.5, th["secondary"] + "66"),
        alignment=ft.alignment.center,
        scale=ft.Scale(0.8),
        animate_scale=ft.Animation(550, ft.AnimationCurve.EASE_OUT_BACK),
    )

    splash_badge = ft.Container(
        content=ft.Text("ARS3NBAR EDITION • V2.1", size=10, weight=ft.FontWeight.BOLD, color=th["primary"]),
        padding=ft.padding.symmetric(horizontal=12, vertical=5),
        border_radius=20,
        bgcolor=th["primary"] + "1A",
        border=ft.border.all(1, th["primary"] + "55"),
    )

    splash_view = ft.Container(
        content=ft.Column(
            [
                splash_badge,
                ft.Container(height=18),
                splash_outer,
                ft.Container(height=18),
                ft.Text("ABvpn 2.1", size=32, weight=ft.FontWeight.BOLD, color="#F8FAFC"),
                ft.Text("SECURE NODE SCANNER & PROXY HUB", size=11, weight=ft.FontWeight.W600, color="#64748B"),
                ft.Container(height=30),
                splash_bar,
                ft.Container(height=6),
                splash_percent,
                splash_step,
            ],
            alignment=ft.MainAxisAlignment.CENTER,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        ),
        expand=True,
        gradient=ft.LinearGradient(
            begin=ft.alignment.top_center,
            end=ft.alignment.bottom_center,
            colors=[th["card"], th["bg"]],
        ),
        alignment=ft.alignment.center,
        opacity=1.0,
        animate_opacity=ft.Animation(400),
    )
    # --- ГЛАВНЫЙ РЕАКТОР И ТЕЛЕМЕТРИЯ ---
    core_icon = ft.Icon(ft.Icons.SHIELD_MOON_ROUNDED, color=th["primary"], size=42)
    core_label = ft.Text("SCAN", size=11, weight=ft.FontWeight.BOLD, color="#F8FAFC")

    inner_core = ft.Container(
        content=ft.Column(
            [core_icon, core_label],
            alignment=ft.MainAxisAlignment.CENTER,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=2,
        ),
        width=98,
        height=98,
        border_radius=49,
        bgcolor=th["card"],
        border=ft.border.all(2, th["primary"]),
        alignment=ft.alignment.center,
        scale=ft.Scale(1.0),
        animate_scale=ft.Animation(450, ft.AnimationCurve.EASE_IN_OUT),
        shadow=ft.BoxShadow(blur_radius=28, color=th["primary"] + "55"),
    )

    outer_ring = ft.Container(
        content=inner_core,
        width=124,
        height=124,
        border_radius=62,
        border=ft.border.all(1.5, th["secondary"] + "66"),
        alignment=ft.alignment.center,
        scale=ft.Scale(1.0),
        animate_scale=ft.Animation(600, ft.AnimationCurve.EASE_IN_OUT),
    )

    status_badge = ft.Text("Нажми на реактор для поиска узлов", size=12, color="#94A3B8", text_align=ft.TextAlign.CENTER)

    stat_count = ft.Text("0", size=15, weight=ft.FontWeight.BOLD, color="#F8FAFC")
    stat_best = ft.Text("—", size=15, weight=ft.FontWeight.BOLD, color="#34D399")
    stat_proto = ft.Text("ALL", size=15, weight=ft.FontWeight.BOLD, color=th["primary"])

    def make_stat_box(title: str, val_ctrl: ft.Text):
        return ft.Container(
            content=ft.Column(
                [val_ctrl, ft.Text(title, size=10, color="#64748B")],
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=2,
            ),
            expand=True,
            padding=ft.padding.symmetric(vertical=8),
            border_radius=12,
            bgcolor=th["card"],
            border=ft.border.all(1, th["primary"] + "22"),
        )

    stat_box_1 = make_stat_box("УЗЛОВ", stat_count)
    stat_box_2 = make_stat_box("ЛУЧШИЙ ПИНГ", stat_best)
    stat_box_3 = make_stat_box("ФИЛЬТР", stat_proto)
    stats_row = ft.Row([stat_box_1, stat_box_2, stat_box_3], spacing=8)

    active_title = ft.Text("Узел не выбран", size=13, weight=ft.FontWeight.W600, color="#F1F5F9")
    active_sub = ft.Text("Нажмите на любой сервер из списка ниже", size=11, color="#64748B")

    def copy_key(e):
        if state["selected_uri"]:
            page.set_clipboard(state["selected_uri"])
            status_badge.value = "Ключ скопирован! Вставьте его в v2rayNG / Hiddify"
            status_badge.color = "#34D399"
            inner_core.scale = ft.Scale(1.15)
            outer_ring.scale = ft.Scale(1.08)
            page.update()
            time.sleep(0.25)
            inner_core.scale = ft.Scale(1.0)
            outer_ring.scale = ft.Scale(1.0)
            page.update()

    copy_btn = ft.Container(
        content=ft.Row(
            [ft.Icon(ft.Icons.COPY_ALL_ROUNDED, color="#060913", size=18), ft.Text("СКОПИРОВАТЬ КЛЮЧ", size=13, weight=ft.FontWeight.BOLD, color="#060913")],
            alignment=ft.MainAxisAlignment.CENTER,
            spacing=8,
        ),
        height=40,
        border_radius=12,
        gradient=ft.LinearGradient(colors=[th["primary"], th["secondary"]]),
        opacity=0.35,
        disabled=True,
        on_click=copy_key,
        animate_opacity=ft.Animation(250),
    )

    active_card = ft.Container(
        content=ft.Column([active_title, active_sub, copy_btn], spacing=6),
        padding=12,
        border_radius=16,
        bgcolor=th["card"],
        border=ft.border.all(1, th["primary"] + "44"),
    )

    servers_list = ft.ListView(expand=True, spacing=8)

    def select_node(node):
        ping, proto, host, port, remark, uri = node
        state["selected_uri"] = uri
        active_title.value = f"[{proto}] {remark} • {ping} мс"
        active_sub.value = f"{host}:{port}"
        copy_btn.disabled = False
        copy_btn.opacity = 1.0
        page.update()

    def render_nodes():
        servers_list.controls.clear()
        cur_th = THEMES[state["theme"]]
        filtered = [
            n for n in state["nodes"]
            if state["filter"] == "ALL" or n[1] == state["filter"]
        ]
        for n in filtered:
            ping, proto, host, port, remark, uri = n
            p_color = "#34D399" if ping < 130 else ("#FBBF24" if ping < 260 else "#F87171")
            card = ft.Container(
                content=ft.Row(
                    [
                        ft.Row(
                            [
                                ft.Container(
                                    content=ft.Text(proto[:4], size=10, weight=ft.FontWeight.BOLD, color=cur_th["primary"]),
                                    padding=ft.padding.symmetric(horizontal=7, vertical=4),
                                    border_radius=8,
                                    bgcolor=cur_th["primary"] + "22",
                                ),
                                ft.Column(
                                    [
                                        ft.Text(remark, size=13, weight=ft.FontWeight.W600, color="#F1F5F9"),
                                        ft.Text(f"{host}:{port}", size=11, color="#64748B"),
                                    ],
                                    spacing=1,
                                ),
                            ],
                            spacing=10,
                        ),
                        ft.Container(
                            content=ft.Text(f"{ping} ms", size=11, weight=ft.FontWeight.BOLD, color=p_color),
                            padding=ft.padding.symmetric(horizontal=8, vertical=3),
                            border_radius=8,
                            bgcolor=p_color + "1A",
                        ),
                    ],
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                ),
                padding=10,
                border_radius=13,
                bgcolor=cur_th["card"],
                border=ft.border.all(1, cur_th["primary"] + "22"),
                on_click=lambda _, node=n: select_node(node),
            )
            servers_list.controls.append(card)
        page.update()
    def start_scan(e):
        if state["scanning"]:
            return
        state["scanning"] = True
        core_label.value = "SCANNING"
        inner_core.scale = ft.Scale(1.12)
        outer_ring.scale = ft.Scale(1.16)
        status_badge.value = "Сканируем узлы и замеряем пинг..."
        status_badge.color = "#FBBF24"
        page.update()

        def worker():
            raw_list = []
            for url in SOURCES:
                try:
                    r = requests.get(url, timeout=6)
                    if r.status_code == 200:
                        for l in r.text.splitlines():
                            l = l.strip()
                            if l.startswith(("vless://", "trojan://", "ss://")):
                                raw_list.append(l)
                except Exception:
                    continue

            candidates = []
            for uri in raw_list[:120]:
                proto, host, port, remark = parse_node(uri)
                if host and port:
                    candidates.append((proto, host, port, remark, uri))

            found = []
            with ThreadPoolExecutor(max_workers=15) as pool:
                future_map = {pool.submit(check_ping, c[1], c[2]): c for c in candidates}
                for fut in as_completed(future_map):
                    ping = fut.result()
                    if ping is not None:
                        proto, host, port, remark, uri = future_map[fut]
                        found.append((ping, proto, host, port, remark, uri))
                    if len(found) >= 25:
                        break

            found.sort(key=lambda x: x[0])
            state["nodes"] = found
            state["scanning"] = False
            core_label.value = "READY"
            inner_core.scale = ft.Scale(1.0)
            outer_ring.scale = ft.Scale(1.0)

            stat_count.value = str(len(found))
            if found:
                stat_best.value = f"{found[0][0]} ms"
                status_badge.value = f"Активных узлов: {len(found)} • Готово к работе"
                status_badge.color = "#34D399"
            else:
                stat_best.value = "—"
                status_badge.value = "Серверы не ответили. Повторите."
                status_badge.color = "#F87171"
            render_nodes()

        threading.Thread(target=worker, daemon=True).start()

    outer_ring.on_click = start_scan

    def set_filter(f):
        state["filter"] = f
        stat_proto.value = f
        for chip in filter_row.controls:
            chip.selected = (chip.label.value == f)
        render_nodes()

    filter_row = ft.Row(
        [
            ft.Chip(label=ft.Text(f), selected=(f == "ALL"), on_select=lambda _, v=f: set_filter(v))
            for f in ["ALL", "VLESS", "TROJAN", "SS"]
        ],
        alignment=ft.MainAxisAlignment.CENTER,
        spacing=6,
    )

    ip_input = ft.TextField(label="IP или домен", hint_text="1.1.1.1", expand=True, height=42, text_size=12, border_radius=10)
    port_input = ft.TextField(label="Порт", value="443", width=74, height=42, text_size=12, border_radius=10)
    ping_res = ft.Text("", size=12, weight=ft.FontWeight.BOLD)

    def manual_ping(e):
        h = ip_input.value.strip()
        try:
            p = int(port_input.value.strip())
        except Exception:
            p = 443
        if not h:
            return
        ping_res.value = "..."
        ping_res.color = "#FBBF24"
        page.update()

        def run_p():
            res = check_ping(h, p, timeout=2.0)
            if res is not None:
                ping_res.value = f"{res} ms"
                ping_res.color = "#34D399"
            else:
                ping_res.value = "Таймаут"
                ping_res.color = "#F87171"
            page.update()

        threading.Thread(target=run_p, daemon=True).start()

    ping_tool = ft.Row(
        [
            ip_input,
            port_input,
            ft.IconButton(ft.Icons.SPEED_ROUNDED, icon_color=th["primary"], on_click=manual_ping),
            ping_res,
        ],
        spacing=6,
    )

    def apply_theme(theme_name):
        state["theme"] = theme_name
        c = THEMES[theme_name]
        page.bgcolor = c["bg"]
        main_view.bgcolor = c["bg"]
        core_icon.color = c["primary"]
        stat_proto.color = c["primary"]
        inner_core.bgcolor = c["card"]
        inner_core.border = ft.border.all(2, c["primary"])
        inner_core.shadow = ft.BoxShadow(blur_radius=28, color=c["primary"] + "55")
        outer_ring.border = ft.border.all(1.5, c["secondary"] + "66")
        copy_btn.gradient = ft.LinearGradient(colors=[c["primary"], c["secondary"]])
        active_card.bgcolor = c["card"]
        active_card.border = ft.border.all(1, c["primary"] + "44")
        for box in (stat_box_1, stat_box_2, stat_box_3):
            box.bgcolor = c["card"]
            box.border = ft.border.all(1, c["primary"] + "22")
        render_nodes()

    theme_menu = ft.PopupMenuButton(
        icon=ft.Icons.PALETTE_ROUNDED,
        icon_color=th["primary"],
        items=[ft.PopupMenuItem(text=name, on_click=lambda _, n=name: apply_theme(n)) for name in THEMES],
    )

    header = ft.Row(
        [
            ft.Row(
                [
                    ft.Icon(ft.Icons.BOLT_ROUNDED, color=th["primary"], size=24),
                    ft.Text("ABvpn 2.1", size=19, weight=ft.FontWeight.BOLD, color="#F8FAFC"),
                ],
                spacing=6,
            ),
            ft.Row(
                [
                    ft.IconButton(ft.Icons.SEND_ROUNDED, icon_color="#38BDF8", icon_size=20, on_click=lambda _: page.launch_url(TG_URL)),
                    ft.IconButton(ft.Icons.MUSIC_NOTE_ROUNDED, icon_color="#F472B6", icon_size=20, on_click=lambda _: page.launch_url(TT_URL)),
                    theme_menu,
                ],
                spacing=0,
            ),
        ],
        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
    )

    main_view = ft.Container(
        content=ft.Column(
            [
                header,
                ft.Container(content=outer_ring, alignment=ft.alignment.center, padding=ft.padding.symmetric(vertical=2)),
                status_badge,
                stats_row,
                active_card,
                filter_row,
                servers_list,
                ping_tool,
            ],
            spacing=8,
            expand=True,
        ),
        padding=16,
        bgcolor=th["bg"],
        expand=True,
    )

    page.add(splash_view)

    def run_splash():
        steps = [
            (0.25, "25%", "Загрузка модулей VLESS / Trojan / SS...", 1.05),
            (0.55, "55%", "Подключение к облачным источникам...", 0.96),
            (0.85, "85%", "Калибровка 15-поточного сканера...", 1.03),
            (1.00, "100%", "ABvpn 2.1 готов к работе!", 1.0),
        ]
        for val, pct, msg, sc in steps:
            time.sleep(0.35)
            splash_bar.value = val
            splash_percent.value = pct
            splash_step.value = msg
            splash_outer.scale = ft.Scale(sc)
            page.update()

        time.sleep(0.3)
        splash_view.opacity = 0.0
        page.update()
        time.sleep(0.35)
        page.controls.clear()
        page.add(main_view)
        page.update()

    threading.Thread(target=run_splash, daemon=True).start()


ft.app(target=main)
