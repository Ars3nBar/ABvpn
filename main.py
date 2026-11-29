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
    "https://ghproxy.net/https://githubusercontent.com",
]

TG_URL = "https://t.me"
TT_URL = "https://tiktok.com"

THEMES = {
    "Cyber Blue": {"primary": "#38BDF8", "secondary": "#6366F1", "bg": "#050811", "card": "#0D1426", "surface": "#131D36"},
    "Neon Purple": {"primary": "#C084FC", "secondary": "#EC4899", "bg": "#090512", "card": "#150D26", "surface": "#21143B"},
    "Matrix Green": {"primary": "#34D399", "secondary": "#06B6D4", "bg": "#040A08", "card": "#0B1915", "surface": "#122922"},
    "Crimson Red": {"primary": "#F87171", "secondary": "#F59E0B", "bg": "#0E0507", "card": "#1C0B0F", "surface": "#2B1117"},
}


def parse_node(uri: str):
    try:
        proto, rest = uri.split("://", 1)
        proto = proto.upper()
        remark = "Global Node"
        if "#" in rest:
            rest, raw_remark = rest.split("#", 1)
            remark = requests.utils.unquote(raw_remark).strip()
            remark = re.sub(r'[\x00-\x1f]', '', remark)[:22] or "Global Node"
        if "@" in rest:
            _, after_at = rest.split("@", 1)
            host_port = after_at.split("?", 1).pop(0)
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
    page.window.height = 810
    page.padding = 0

    # --- КАСТОМНЫЙ ТРОЙНОЙ ЭКРАН ЗАГРУЗКИ (SPLASH SCREEN) ---
    splash_bar = ft.ProgressBar(width=250, height=7, border_radius=6, color=th["primary"], bgcolor="#1E293B", value=0.05)
    splash_pct = ft.Text("05%", size=13, weight=ft.FontWeight.BOLD, color=th["primary"])
    splash_step = ft.Text("Инициализация крипто-движка...", size=12, color="#94A3B8")

    splash_core = ft.Container(
        content=ft.Icon(ft.Icons.SHIELD_MOON_ROUNDED, color="#050811", size=54),
        width=96,
        height=96,
        border_radius=48,
        gradient=ft.LinearGradient(
            begin=ft.alignment.top_left,
            end=ft.alignment.bottom_right,
            colors=[th["primary"], th["secondary"]],
        ),
        alignment=ft.alignment.center,
        shadow=ft.BoxShadow(blur_radius=36, color=th["primary"] + "99"),
    )

    splash_mid_ring = ft.Container(
        content=splash_core,
        width=128,
        height=128,
        border_radius=64,
        border=ft.border.all(2, th["primary"] + "AA"),
        alignment=ft.alignment.center,
    )

    splash_outer_ring = ft.Container(
        content=splash_mid_ring,
        width=162,
        height=162,
        border_radius=81,
        border=ft.border.all(1.5, th["secondary"] + "55"),
        alignment=ft.alignment.center,
        scale=ft.Scale(0.75),
        animate_scale=ft.Animation(600, ft.AnimationCurve.EASE_OUT_BACK),
    )

    splash_pill = ft.Container(
        content=ft.Row(
            [
                ft.Icon(ft.Icons.VERIFIED_ROUNDED, color=th["primary"], size=14),
                ft.Text("ARS3NBAR STUDIO • BUILD 2.1", size=10, weight=ft.FontWeight.BOLD, color=th["primary"]),
            ],
            tight=True,
            spacing=6,
        ),
        padding=ft.padding.symmetric(horizontal=14, vertical=6),
        border_radius=20,
        bgcolor=th["primary"] + "1A",
        border=ft.border.all(1, th["primary"] + "55"),
    )

    splash_view = ft.Container(
        content=ft.Column(
            [
                splash_pill,
                ft.Container(height=22),
                splash_outer_ring,
                ft.Container(height=22),
                ft.Text("ABvpn 2.1", size=34, weight=ft.FontWeight.BOLD, color="#F8FAFC"),
                ft.Text("NEXT-GEN PROXY & NODE SCANNER", size=11, weight=ft.FontWeight.W600, color="#64748B"),
                ft.Container(height=34),
                splash_bar,
                ft.Container(height=8),
                splash_pct,
                splash_step,
            ],
            alignment=ft.MainAxisAlignment.CENTER,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        ),
        expand=True,
        gradient=ft.LinearGradient(
            begin=ft.alignment.top_center,
            end=ft.alignment.bottom_center,
            colors=[th["surface"], th["bg"]],
        ),
        alignment=ft.alignment.center,
        opacity=1.0,
        animate_opacity=ft.Animation(400),
    )
    # --- ГЛАВНЫЙ КАСТОМНЫЙ РЕАКТОР И КНОПКИ ---
    core_icon = ft.Icon(ft.Icons.SHIELD_MOON_ROUNDED, color="#050811", size=40)
    core_label = ft.Text("SCAN", size=11, weight=ft.FontWeight.BOLD, color="#050811")

    inner_core = ft.Container(
        content=ft.Column(
            [core_icon, core_label],
            alignment=ft.MainAxisAlignment.CENTER,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=1,
        ),
        width=92,
        height=92,
        border_radius=46,
        gradient=ft.LinearGradient(
            begin=ft.alignment.top_left,
            end=ft.alignment.bottom_right,
            colors=[th["primary"], th["secondary"]],
        ),
        alignment=ft.alignment.center,
        scale=ft.Scale(1.0),
        animate_scale=ft.Animation(400, ft.AnimationCurve.EASE_IN_OUT),
        shadow=ft.BoxShadow(blur_radius=30, color=th["primary"] + "77"),
    )

    outer_ring = ft.Container(
        content=inner_core,
        width=122,
        height=122,
        border_radius=61,
        bgcolor=th["card"],
        border=ft.border.all(2, th["primary"] + "88"),
        alignment=ft.alignment.center,
        scale=ft.Scale(1.0),
        animate_scale=ft.Animation(550, ft.AnimationCurve.EASE_IN_OUT),
    )

    status_badge = ft.Text("Нажми на реактор для поиска быстрых узлов", size=12, color="#94A3B8", text_align=ft.TextAlign.CENTER)

    stat_count = ft.Text("0", size=15, weight=ft.FontWeight.BOLD, color="#F8FAFC")
    stat_best = ft.Text("—", size=15, weight=ft.FontWeight.BOLD, color="#34D399")
    stat_proto = ft.Text("ALL", size=15, weight=ft.FontWeight.BOLD, color=th["primary"])

    def make_stat_box(title: str, val_ctrl: ft.Text):
        return ft.Container(
            content=ft.Column(
                [val_ctrl, ft.Text(title, size=9, weight=ft.FontWeight.W600, color="#64748B")],
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=2,
            ),
            expand=True,
            padding=ft.padding.symmetric(vertical=8),
            border_radius=14,
            bgcolor=th["card"],
            border=ft.border.all(1, th["primary"] + "2A"),
        )

    stat_box_1 = make_stat_box("АКТИВНЫХ", stat_count)
    stat_box_2 = make_stat_box("МИН. ПИНГ", stat_best)
    stat_box_3 = make_stat_box("РЕЖИМ", stat_proto)
    stats_row = ft.Row([stat_box_1, stat_box_2, stat_box_3], spacing=8)

    active_title = ft.Text("Узел не выбран", size=13, weight=ft.FontWeight.W600, color="#F1F5F9")
    active_sub = ft.Text("Тапни по любому серверу из списка ниже", size=11, color="#64748B")

    def copy_key(e):
        if state["selected_uri"]:
            page.set_clipboard(state["selected_uri"])
            status_badge.value = "Ключ скопирован! Вставь в v2rayNG / Hiddify"
            status_badge.color = "#34D399"
            inner_core.scale = ft.Scale(1.16)
            outer_ring.scale = ft.Scale(1.08)
            page.update()
            time.sleep(0.25)
            inner_core.scale = ft.Scale(1.0)
            outer_ring.scale = ft.Scale(1.0)
            page.update()

    copy_btn = ft.Container(
        content=ft.Row(
            [
                ft.Icon(ft.Icons.COPY_ALL_ROUNDED, color="#050811", size=18),
                ft.Text("СКОПИРОВАТЬ КЛЮЧ ПОДКЛЮЧЕНИЯ", size=12, weight=ft.FontWeight.BOLD, color="#050811"),
            ],
            alignment=ft.MainAxisAlignment.CENTER,
            spacing=8,
        ),
        height=42,
        border_radius=13,
        gradient=ft.LinearGradient(colors=[th["primary"], th["secondary"]]),
        shadow=ft.BoxShadow(blur_radius=16, color=th["primary"] + "44"),
        opacity=0.35,
        disabled=True,
        on_click=copy_key,
        animate_opacity=ft.Animation(250),
    )

    active_card = ft.Container(
        content=ft.Column([active_title, active_sub, copy_btn], spacing=6),
        padding=13,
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
        for node in state["nodes"]:
            ping, proto, host, port, remark, uri = node
            if state["filter"] != "ALL" and proto != state["filter"]:
                continue
            p_color = "#34D399" if ping < 130 else ("#FBBF24" if ping < 260 else "#F87171")
            card = ft.Container(
                content=ft.Row(
                    [
                        ft.Row(
                            [
                                ft.Container(
                                    content=ft.Text(proto[:4], size=10, weight=ft.FontWeight.BOLD, color=cur_th["primary"]),
                                    padding=ft.padding.symmetric(horizontal=8, vertical=5),
                                    border_radius=9,
                                    bgcolor=cur_th["primary"] + "22",
                                    border=ft.border.all(1, cur_th["primary"] + "44"),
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
                            padding=ft.padding.symmetric(horizontal=9, vertical=4),
                            border_radius=9,
                            bgcolor=p_color + "1A",
                            border=ft.border.all(1, p_color + "44"),
                        ),
                    ],
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                ),
                padding=11,
                border_radius=14,
                bgcolor=cur_th["card"],
                border=ft.border.all(1, cur_th["primary"] + "2A"),
                on_click=lambda _, n=node: select_node(n),
            )
            servers_list.controls.append(card)
        page.update()
    def start_scan(e):
        if state["scanning"]:
            return
        state["scanning"] = True
        core_label.value = "WAIT"
        inner_core.scale = ft.Scale(1.12)
        outer_ring.scale = ft.Scale(1.16)
        status_badge.value = "Сканируем узлы и замеряем задержку..."
        status_badge.color = "#FBBF24"
        page.update()

        def worker():
            raw_list = []
            for url in SOURCES:
                try:
                    r = requests.get(url, timeout=6)
                    if r.status_code == 200:
                        for line in r.text.splitlines():
                            line = line.strip()
                            if line.startswith(("vless://", "trojan://", "ss://")):
                                raw_list.append(line)
                except Exception:
                    continue

            candidates = []
            for uri in raw_list[:130]:
                proto, host, port, remark = parse_node(uri)
                if host and port:
                    candidates.append((proto, host, port, remark, uri))

            found = []
            with ThreadPoolExecutor(max_workers=16) as pool:
                future_map = {}
                for item in candidates:
                    proto, host, port, remark, uri = item
                    fut = pool.submit(check_ping, host, port)
                    future_map[fut] = item

                for fut in as_completed(future_map):
                    ping = fut.result()
                    if ping is not None:
                        proto, host, port, remark, uri = future_map[fut]
                        found.append((ping, proto, host, port, remark, uri))
                    if len(found) >= 25:
                        break

            found.sort()
            state["nodes"] = found
            state["scanning"] = False
            core_label.value = "READY"
            inner_core.scale = ft.Scale(1.0)
            outer_ring.scale = ft.Scale(1.0)

            stat_count.value = str(len(found))
            if found:
                best_ping, _, _, _, _, _ = found.copy().pop(0)
                stat_best.value = f"{best_ping} ms"
                status_badge.value = f"Найдено узлов: {len(found)} • Выбери лучший"
                status_badge.color = "#34D399"
            else:
                stat_best.value = "—"
                status_badge.value = "Нет ответа от источников. Попробуй снова."
                status_badge.color = "#F87171"
            render_nodes()

        threading.Thread(target=worker, daemon=True).start()

    outer_ring.on_click = start_scan

    # --- КАСТОМНЫЕ КНОПКИ-ФИЛЬТРЫ ---
    filter_buttons = {}

    def update_filter_styles():
        cur_th = THEMES[state["theme"]]
        for name, btn in filter_buttons.items():
            active = (state["filter"] == name)
            btn.bgcolor = cur_th["primary"] if active else cur_th["card"]
            btn.border = ft.border.all(1, cur_th["primary"] if active else cur_th["primary"] + "33")
            btn.content.color = "#050811" if active else "#94A3B8"

    def set_filter(f_name):
        state["filter"] = f_name
        stat_proto.value = f_name
        update_filter_styles()
        render_nodes()

    for f_name in ["ALL", "VLESS", "TROJAN", "SS"]:
        btn = ft.Container(
            content=ft.Text(f_name, size=11, weight=ft.FontWeight.BOLD, color="#050811" if f_name == "ALL" else "#94A3B8"),
            padding=ft.padding.symmetric(horizontal=14, vertical=7),
            border_radius=11,
            bgcolor=th["primary"] if f_name == "ALL" else th["card"],
            border=ft.border.all(1, th["primary"] if f_name == "ALL" else th["primary"] + "33"),
            on_click=lambda _, v=f_name: set_filter(v),
            animate=ft.Animation(200),
        )
        filter_buttons[f_name] = btn

    filter_row = ft.Row(list(filter_buttons.values()), alignment=ft.MainAxisAlignment.CENTER, spacing=8)

    # --- КАСТОМНЫЙ ПИНГЕР IP:PORT ---
    ip_input = ft.TextField(
        label="IP или домен",
        hint_text="1.1.1.1",
        expand=True,
        height=44,
        text_size=12,
        border_radius=12,
        bgcolor=th["card"],
        border_color=th["primary"] + "44",
    )
    port_input = ft.TextField(
        label="Порт",
        value="443",
        width=74,
        height=44,
        text_size=12,
        border_radius=12,
        bgcolor=th["card"],
        border_color=th["primary"] + "44",
    )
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

    ping_btn = ft.Container(
        content=ft.Icon(ft.Icons.SPEED_ROUNDED, color="#050811", size=20),
        width=44,
        height=44,
        border_radius=12,
        gradient=ft.LinearGradient(colors=[th["primary"], th["secondary"]]),
        alignment=ft.alignment.center,
        on_click=manual_ping,
    )

    ping_tool = ft.Row([ip_input, port_input, ping_btn, ping_res], spacing=6)
    def apply_theme(theme_name):
        state["theme"] = theme_name
        c = THEMES[theme_name]
        page.bgcolor = c["bg"]
        main_view.bgcolor = c["bg"]
        stat_proto.color = c["primary"]
        inner_core.gradient = ft.LinearGradient(begin=ft.alignment.top_left, end=ft.alignment.bottom_right, colors=[c["primary"], c["secondary"]])
        inner_core.shadow = ft.BoxShadow(blur_radius=30, color=c["primary"] + "77")
        outer_ring.bgcolor = c["card"]
        outer_ring.border = ft.border.all(2, c["primary"] + "88")
        copy_btn.gradient = ft.LinearGradient(colors=[c["primary"], c["secondary"]])
        ping_btn.gradient = ft.LinearGradient(colors=[c["primary"], c["secondary"]])
        active_card.bgcolor = c["card"]
        active_card.border = ft.border.all(1, c["primary"] + "44")
        for box in (stat_box_1, stat_box_2, stat_box_3):
            box.bgcolor = c["card"]
            box.border = ft.border.all(1, c["primary"] + "2A")
        update_filter_styles()
        render_nodes()

    theme_menu = ft.PopupMenuButton(
        icon=ft.Icons.PALETTE_ROUNDED,
        icon_color=th["primary"],
        items=[ft.PopupMenuItem(text=name, on_click=lambda _, n=name: apply_theme(n)) for name in THEMES],
    )

    def make_social_btn(icon_data, color_hex: str, url: str):
        return ft.Container(
            content=ft.Icon(icon_data, color=color_hex, size=18),
            width=36,
            height=36,
            border_radius=10,
            bgcolor=th["card"],
            border=ft.border.all(1, color_hex + "44"),
            alignment=ft.alignment.center,
            on_click=lambda _: page.launch_url(url),
        )

    header = ft.Row(
        [
            ft.Row(
                [
                    ft.Container(
                        content=ft.Icon(ft.Icons.BOLT_ROUNDED, color="#050811", size=20),
                        width=34,
                        height=34,
                        border_radius=10,
                        gradient=ft.LinearGradient(colors=[th["primary"], th["secondary"]]),
                        alignment=ft.alignment.center,
                    ),
                    ft.Column(
                        [
                            ft.Text("ABvpn 2.1", size=18, weight=ft.FontWeight.BOLD, color="#F8FAFC"),
                            ft.Text("by Ars3nBar", size=10, color="#64748B"),
                        ],
                        spacing=0,
                    ),
                ],
                spacing=8,
            ),
            ft.Row(
                [
                    make_social_btn(ft.Icons.SEND_ROUNDED, "#38BDF8", TG_URL),
                    make_social_btn(ft.Icons.MUSIC_NOTE_ROUNDED, "#F472B6", TT_URL),
                    theme_menu,
                ],
                spacing=6,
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
    page.update()

    def run_splash():
        try:
            steps = [
                (0.25, "25%", "Загрузка модулей VLESS / Trojan / SS...", 1.05),
                (0.55, "55%", "Подключение облачных зеркал...", 0.95),
                (0.85, "85%", "Запуск 16-поточного сканера пинга...", 1.04),
                (1.00, "100%", "Система готова!", 1.0),
            ]
            for val, pct, msg, sc in steps:
                time.sleep(0.3)
                splash_bar.value = val
                splash_pct.value = pct
                splash_step.value = msg
                splash_outer_ring.scale = ft.Scale(sc)
                page.update()

            time.sleep(0.25)
            splash_view.opacity = 0.0
            page.update()
            time.sleep(0.3)
            page.clean()
            page.add(main_view)
            page.update()
        except Exception as err:
            page.clean()
            page.add(ft.Text(f"Ошибка: {err}", color="#F87171", size=14))
            page.update()

    page.run_thread(run_splash)


ft.app(target=main)
