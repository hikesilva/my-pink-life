from datetime import date, datetime
from decimal import Decimal, InvalidOperation

import flet as ft

import database as db

PINK = "#c93672"
PLUM = "#47203c"
BORDER = "#f3bfd6"
INCOME = "Receita"
CATEGORIES = ["Alimentação", "Moradia", "Transporte", "Saúde", "Beleza", "Lazer", "Outros"]


def brl(cents):
    text = f"{cents / 100:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"R$ {text}"


def to_cents(text):
    text = (text or "").strip().replace("R$", "").strip()
    if "," in text:
        text = text.replace(".", "").replace(",", ".")
    value = Decimal(text)
    if not value.is_finite() or not Decimal("0.01") <= value <= Decimal("999999999"):
        raise ValueError
    return int(round(value * 100))


def to_iso(text):
    return datetime.strptime((text or "").strip(), "%d/%m/%Y").date().isoformat()


def br_date(iso):
    return date.fromisoformat(iso).strftime("%d/%m/%Y")


def main(page: ft.Page):
    db.init()
    page.title = "My Pink Life"
    page.theme_mode = ft.ThemeMode.LIGHT
    page.theme = ft.Theme(color_scheme_seed=PINK)
    page.bgcolor = "#fdf0f6"
    page.window.width = 400
    page.window.height = 800
    month = date.today().replace(day=1)
    body = ft.ListView(expand=True, spacing=12, padding=24)

    def warn(message):
        page.show_dialog(ft.SnackBar(ft.Text(message)))

    def text(value, size=14, bold=False, color=PLUM):
        return ft.Text(value, size=size, color=color, text_align=ft.TextAlign.CENTER,
                       weight=ft.FontWeight.BOLD if bold else None)

    def card(*controls, on_click=None):
        return ft.Container(
            ft.Column(list(controls), spacing=6), bgcolor="#ffffff", padding=18,
            border_radius=18, border=ft.Border.all(1, BORDER),
            on_click=on_click, ink=on_click is not None)

    def button(label, action):
        return ft.Button(label, on_click=action, bgcolor=PINK, color="#ffffff", height=48)

    def link(label, subtitle, screen):
        return card(ft.Row([
            ft.Column([text(label, 16, True), ft.Text(subtitle, size=12, color="#8a5c7c")],
                      spacing=2, expand=True),
            ft.Icon(ft.Icons.ARROW_FORWARD, color=PINK),
        ]), on_click=lambda e: show(screen))

    def header(label):
        return ft.Row([
            ft.IconButton(ft.Icons.ARROW_BACK, icon_color=PINK,
                          on_click=lambda e: show(home), tooltip="Voltar"),
            text(label, 22, True),
        ])

    def show(screen):
        screen()
        page.update()

    def delete_button(table, item_id, screen):
        def ask(e):
            def confirm(e):
                db.run(f"DELETE FROM {table} WHERE id = ?", (item_id,))
                page.pop_dialog()
                show(screen)

            page.show_dialog(ft.AlertDialog(
                title=ft.Text("Excluir este item?"),
                actions=[
                    ft.TextButton("Cancelar", on_click=lambda e: page.pop_dialog()),
                    ft.TextButton("Excluir", on_click=confirm),
                ]))

        return ft.IconButton(ft.Icons.DELETE_OUTLINE, on_click=ask, tooltip="Excluir")

    def month_rows():
        return db.run("SELECT id, description, category, cents, day FROM money "
                      "WHERE substr(day, 1, 7) = ? ORDER BY day DESC, id DESC",
                      (month.strftime("%Y-%m"),))

    def summary():
        rows = month_rows()
        income = sum(r[3] for r in rows if r[2] == INCOME)
        spent = sum(r[3] for r in rows if r[2] != INCOME)
        return card(
            ft.Column([
                text(f"Saldo de {month.strftime('%m/%Y')}"),
                text(brl(income - spent), 32, True, PINK),
                text(f"Entrou {brl(income)}   Saiu {brl(spent)}", 12),
            ], horizontal_alignment=ft.CrossAxisAlignment.CENTER))

    def home():
        nonlocal month
        month = date.today().replace(day=1)
        avatar = ft.Container(text("MP", 28, True, "#ffffff"), width=96, height=96,
                              bgcolor=PINK, border_radius=48,
                              alignment=ft.Alignment.CENTER)
        body.controls = [
            ft.Column([avatar, text("My Pink Life", 28, True),
                       text("Seu dinheiro e seu dia, do seu jeito.")],
                      horizontal_alignment=ft.CrossAxisAlignment.CENTER),
            summary(),
            link("Entrou dinheiro", "Salário e outras entradas", income_form),
            link("Gastei", "Anote um novo gasto", expense_form),
            link("Meu extrato", "Entradas e gastos por mês", statement),
            link("Minha agenda", "Tarefas e compromissos", agenda),
            link("Meus hábitos", "Marque o que fez hoje", habits),
        ]

    def money_form(is_income):
        value = ft.TextField(label="Valor (R$)", keyboard_type=ft.KeyboardType.NUMBER)
        desc = ft.TextField(label="Descrição", value="Salário" if is_income else "")
        day = ft.TextField(label="Data", value=date.today().strftime("%d/%m/%Y"))
        category = ft.Dropdown(
            label="Categoria", value=CATEGORIES[0], visible=not is_income,
            options=[ft.DropdownOption(key=c, text=c) for c in CATEGORIES])

        def save(e):
            nonlocal month
            try:
                cents, iso = to_cents(value.value), to_iso(day.value)
                if not (desc.value or "").strip():
                    raise ValueError
            except (ValueError, InvalidOperation):
                return warn("Confira o valor, a descrição e a data (dd/mm/aaaa).")
            db.run("INSERT INTO money (description, category, cents, day) VALUES (?,?,?,?)",
                   (desc.value.strip(), INCOME if is_income else category.value, cents, iso))
            month = date.fromisoformat(iso).replace(day=1)
            show(statement)
            warn("Salvo")

        body.controls = [
            header("Entrou dinheiro" if is_income else "Novo gasto"),
            card(value, desc, day, category, button("Salvar", save)),
        ]

    def income_form():
        money_form(True)

    def expense_form():
        money_form(False)

    def change_month(step):
        nonlocal month
        index = month.year * 12 + month.month - 1 + step
        month = date(index // 12, index % 12 + 1, 1)
        show(statement)

    def statement():
        body.controls = [
            header("Meu extrato"),
            ft.Row([
                ft.IconButton(ft.Icons.CHEVRON_LEFT, on_click=lambda e: change_month(-1)),
                text(month.strftime("%m/%Y"), 18, True),
                ft.IconButton(ft.Icons.CHEVRON_RIGHT, on_click=lambda e: change_month(1)),
            ], alignment=ft.MainAxisAlignment.CENTER),
            summary(),
        ]
        for item_id, desc, category, cents, iso in month_rows():
            body.controls.append(card(ft.Row([
                ft.Column([text(desc, 15, True),
                           text(f"{br_date(iso)}, {category}", 12)],
                          spacing=2, expand=True),
                text(brl(cents), 14, True, "#1f7a5a" if category == INCOME else PINK),
                delete_button("money", item_id, statement),
            ])))

    def agenda():
        name = ft.TextField(label="Tarefa ou compromisso")
        day = ft.TextField(label="Data (opcional, dd/mm/aaaa)")

        def save(e):
            try:
                iso = to_iso(day.value) if (day.value or "").strip() else None
                if not (name.value or "").strip():
                    raise ValueError
            except ValueError:
                return warn("Escreva a tarefa e confira a data.")
            db.run("INSERT INTO tasks (title, day) VALUES (?, ?)", (name.value.strip(), iso))
            show(agenda)

        def toggle(item_id, checked):
            db.run("UPDATE tasks SET done = ? WHERE id = ?", (int(checked), item_id))
            show(agenda)

        body.controls = [header("Minha agenda"), card(name, day, button("Adicionar", save))]
        for item_id, label, iso, done in db.run(
                "SELECT id, title, day, done FROM tasks ORDER BY done, day IS NULL, day"):
            body.controls.append(card(ft.Row([
                ft.Checkbox(value=bool(done),
                            on_change=lambda e, i=item_id: toggle(i, e.control.value)),
                ft.Column([ft.Text(label), text(br_date(iso) if iso else "Sem data", 12)],
                          spacing=2, expand=True),
                delete_button("tasks", item_id, agenda),
            ])))

    def habits():
        name = ft.TextField(label="Novo hábito (ex.: beber água)")
        today = date.today().isoformat()

        def save(e):
            if not (name.value or "").strip():
                return warn("Escreva o nome do hábito.")
            db.run("INSERT INTO habits (name) VALUES (?)", (name.value.strip(),))
            show(habits)

        def toggle(item_id, checked):
            sql = ("INSERT OR IGNORE INTO habit_log VALUES (?, ?)" if checked
                   else "DELETE FROM habit_log WHERE habit_id = ? AND day = ?")
            db.run(sql, (item_id, today))
            show(habits)

        body.controls = [header("Meus hábitos"), card(name, button("Adicionar", save))]
        for item_id, label, done, total in db.run(
                "SELECT h.id, h.name, COALESCE(SUM(l.day = ?), 0), COUNT(l.day) "
                "FROM habits h LEFT JOIN habit_log l ON l.habit_id = h.id "
                "GROUP BY h.id ORDER BY h.id", (today,)):
            body.controls.append(card(ft.Row([
                ft.Checkbox(value=bool(done),
                            on_change=lambda e, i=item_id: toggle(i, e.control.value)),
                ft.Column([ft.Text(label), text(f"Dias cumpridos: {total}", 12)],
                          spacing=2, expand=True),
                delete_button("habits", item_id, habits),
            ])))

    page.add(ft.SafeArea(content=body, expand=True))
    show(home)


ft.run(main)