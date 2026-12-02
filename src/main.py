import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
from contextlib import closing
from pathlib import Path
from datetime import date
from decimal import Decimal
from PIL import Image, ImageTk
from database import get_connection

ROOT = Path(__file__).resolve().parent.parent
PRICE = """CASE WHEN EXISTS (
    SELECT 1 FROM order_items oi
    JOIN stock_items st ON st.stock_item_id = oi.stock_item_id
    JOIN orders o ON o.order_id = oi.order_id
    WHERE st.product_id = p.product_id
      AND o.order_date >= date_trunc('month', CURRENT_DATE) - INTERVAL '1 month'
      AND o.order_date < date_trunc('month', CURRENT_DATE)
) THEN p.price ELSE ROUND(p.price * 0.75, 2) END"""


def query(sql, params=()):
    with closing(get_connection()) as conn:
        with conn.cursor() as cur:
            cur.execute(sql, params)
            return cur.fetchall()


def safe(action):
    def run(*args):
        try:
            return action(*args)
        except Exception as error:
            messagebox.showerror('Ошибка', str(error))
    return run


def table(parent, columns, image=False):
    tree = ttk.Treeview(parent, columns=tuple(range(len(columns))),
                        show='tree headings' if image else 'headings', selectmode='browse')
    if image:
        tree.configure(style='Catalog.Treeview')
        tree.heading('#0', text='Фото')
        tree.column('#0', width=100, stretch=False)
    for i, (title, width) in enumerate(columns):
        tree.heading(str(i), text=title)
        tree.column(str(i), width=width, anchor='w')
    scroll = ttk.Scrollbar(parent, orient='vertical', command=tree.yview)
    tree.configure(yscrollcommand=scroll.set)
    scroll.pack(side='right', fill='y')
    tree.pack(fill='both', expand=True)
    return tree


def selected(tree):
    if not tree.selection():
        raise ValueError('Выберите строку')
    return int(tree.selection()[0])


def clear(tree):
    items = tree.get_children()
    if items:
        tree.delete(*items)


def photo(path, size=(80, 60)):
    candidates = []
    if path:
        p = Path(str(path).replace('\\', '/'))
        candidates = [ROOT / p, ROOT / 'resources' / p.name]
    candidates.append(ROOT / 'resources' / 'picture.png')
    for p in candidates:
        try:
            with Image.open(p) as im:
                im.thumbnail(size)
                return ImageTk.PhotoImage(im.copy())
        except (OSError, ValueError):
            pass
    return ImageTk.PhotoImage(Image.new('RGB', size, '#dddddd'))


def money(value):
    return f'{value:.2f}'


@safe
def login():
    rows = query("""SELECT u.user_id, concat_ws(' ', u.last_name, u.first_name,
                  u.middle_name), r.role_name FROM users u JOIN roles r USING(role_id)
                  WHERE u.login = %s""", (entry.get().strip(),))
    if not rows:
        raise ValueError('Логин не найден')
    if rows[0][2] not in ('admin', 'manager', 'user'):
        raise ValueError('Неизвестная роль')
    try:
        show_main(rows[0])
    except Exception:
        show_login()
        raise


def show_login():
    global entry
    for w in root.winfo_children():
        w.destroy()
    frame = ttk.Frame(root, padding=30)
    frame.place(relx=.5, rely=.5, anchor='center')
    ttk.Label(frame, text='Чудо Обувь', font=('Arial', 24, 'bold')).pack(pady=15)
    ttk.Label(frame, text='Введите логин').pack()
    entry = ttk.Entry(frame, width=30)
    entry.pack(pady=10)
    ttk.Button(frame, text='Войти', command=login).pack()
    entry.bind('<Return>', lambda e: login())
    entry.focus_set()


def show_main(user):
    global user_id, role, cart, catalog_tree, search, category, sort
    global cart_tree, total_label, customer, customers, orders_tree, images
    for w in root.winfo_children():
        w.destroy()
    user_id, name, role = user
    cart = {}
    images = []
    orders_tree = None
    header = ttk.Frame(root, padding=10)
    header.pack(fill='x')
    ttk.Label(header, text='Чудо Обувь', font=('Arial', 20, 'bold')).pack(side='left')
    ttk.Button(header, text='Выйти', command=show_login).pack(side='right')
    ttk.Label(header, text=f'{name} | {role}').pack(side='right', padx=15)
    tabs = ttk.Notebook(root)
    tabs.pack(fill='both', expand=True, padx=10, pady=5)
    catalog = ttk.Frame(tabs, padding=8)
    tabs.add(catalog, text='Каталог')
    filters = ttk.Frame(catalog)
    filters.pack(fill='x', pady=5)
    search = tk.StringVar()
    category = tk.StringVar(value='Все категории')
    sort = tk.StringVar(value='По возрастанию')
    ttk.Label(filters, text='Поиск:').pack(side='left')
    ttk.Entry(filters, textvariable=search, width=25).pack(side='left', padx=5)
    categories = ['Все категории'] + [r[0] for r in query('SELECT DISTINCT category FROM products ORDER BY category')]
    ttk.Combobox(filters, textvariable=category, values=categories, state='readonly', width=20).pack(side='left', padx=5)
    ttk.Combobox(filters, textvariable=sort, values=['По возрастанию', 'По убыванию'], state='readonly', width=20).pack(side='left', padx=5)
    ttk.Button(filters, text='Открыть товар', command=safe(open_product)).pack(side='right')
    catalog_tree = table(catalog, [('Категория', 110), ('Название', 150), ('Производитель', 130), ('Состав', 120), ('Цена, руб.', 100), ('Остаток', 80)], True)
    catalog_tree.tag_configure('low', background='#ffcccc')
    catalog_tree.bind('<Double-1>', safe(open_product))
    catalog_tree.bind('<Return>', safe(open_product))
    for var in (search, category, sort):
        var.trace_add('write', safe(refresh_catalog))
    basket = ttk.Frame(tabs, padding=8)
    tabs.add(basket, text='Корзина')
    controls = ttk.Frame(basket)
    controls.pack(fill='x', pady=5)
    customer = tk.StringVar()
    customers = {}
    if role in ('admin', 'manager'):
        for uid, fullname in query("SELECT user_id, concat_ws(' ', last_name, first_name, middle_name) FROM users ORDER BY last_name, user_id"):
            customers[f'{uid} — {fullname}'] = uid
        customer.set(next((label for label, uid in customers.items() if uid == user_id), ''))
        ttk.Label(controls, text='Клиент:').pack(side='left')
        ttk.Combobox(controls, textvariable=customer, values=list(customers), state='readonly', width=32).pack(side='left', padx=5)
    ttk.Button(controls, text='Оформить заказ', command=safe(checkout)).pack(side='right')
    ttk.Button(controls, text='Удалить позицию', command=safe(remove_cart)).pack(side='right', padx=5)
    total_label = ttk.Label(basket, text='Итого: 0.00 руб.')
    total_label.pack(anchor='e', pady=5)
    cart_tree = table(basket, [('Товар', 220), ('Размер', 80), ('Количество', 100), ('Цена', 110), ('Сумма', 110)])
    if role in ('admin', 'manager'):
        orders = ttk.Frame(tabs, padding=8)
        tabs.add(orders, text='Управление заказами')
        bar = ttk.Frame(orders)
        bar.pack(fill='x', pady=5)
        ttk.Button(bar, text='Новый заказ', command=lambda: tabs.select(catalog)).pack(side='left')
        ttk.Button(bar, text='Состав заказа', command=safe(open_order)).pack(side='left', padx=5)
        ttk.Button(bar, text='Удалить заказ', command=safe(delete_order)).pack(side='left')
        if role == 'admin':
            ttk.Button(bar, text='Изменить дату', command=safe(edit_date)).pack(side='left', padx=5)
        orders_tree = table(orders, [('Номер', 90), ('Дата', 130), ('Клиент', 300), ('Сумма, руб.', 150)])
        orders_tree.bind('<Double-1>', safe(open_order))
        refresh_orders()
    refresh_catalog()


def refresh_catalog(*args):
    rows = query(f"""SELECT p.product_id, p.category, p.name, p.manufacturer,
        p.composition, {PRICE}, COALESCE((SELECT SUM(quantity) FROM stock_items
        WHERE product_id = p.product_id), 0), p.image_path
        FROM products p""")
    clear(catalog_tree)
    images.clear()
    text = search.get().strip().casefold()
    # Описание тоже участвует в поиске, хотя не выводится в таблице.
    descriptions = dict(query('SELECT product_id, description FROM products'))
    rows = [r for r in rows if (category.get() == 'Все категории' or r[1] == category.get())
            and text in (r[2] + ' ' + (descriptions.get(r[0]) or '')).casefold()]
    rows.sort(key=lambda r: r[5], reverse=sort.get() == 'По убыванию')
    for pid, cat, name, brand, comp, price, qty, path in rows:
        img = photo(path)
        images.append(img)
        catalog_tree.insert('', 'end', iid=str(pid), image=img,
                            values=(cat, name, brand, comp or '', money(price), qty),
                            tags=('low',) if qty <= 3 else ())


def open_product(*args):
    pid = selected(catalog_tree)
    rows = query(f'SELECT p.name, p.category, p.manufacturer, p.composition, p.description, p.image_path, {PRICE} FROM products p WHERE p.product_id = %s', (pid,))
    if not rows:
        raise ValueError('Товар не найден')
    name, cat, brand, comp, desc, path, price = rows[0]
    stock = query('SELECT st.stock_item_id, s.size_value, st.quantity FROM stock_items st JOIN sizes s USING(size_id) WHERE st.product_id = %s ORDER BY s.size_value', (pid,))
    win = tk.Toplevel(root)
    win.title(name)
    win.geometry('480x550')
    img = photo(path, (200, 150))
    label = ttk.Label(win, image=img)
    label.image = img
    label.pack(pady=10)
    ttk.Label(win, text=f'{brand} {name}', font=('Arial', 16, 'bold')).pack()
    ttk.Label(win, text=f'{cat} | {comp or ""}\n{desc or ""}\nЦена: {money(price)} руб.', wraplength=420, justify='center').pack(pady=8)
    available = {f'{size} (доступно {qty - cart.get(sid, (None,None,0,None))[2]})': (sid, size, qty)
                 for sid, size, qty in stock if qty > cart.get(sid, (None,None,0,None))[2]}
    ttk.Label(win, text='Размеры: ' + ', '.join(f'{size}: {qty} шт.' for _, size, qty in stock), wraplength=420).pack(pady=5)
    size_box = ttk.Combobox(win, values=list(available), state='readonly', width=28)
    size_box.pack(pady=5)
    if available:
        size_box.current(0)
    amount = ttk.Entry(win, width=10)
    amount.insert(0, '1')
    ttk.Label(win, text='Количество').pack()
    amount.pack(pady=5)

    @safe
    def add():
        if size_box.get() not in available:
            raise ValueError('Нет доступного размера')
        sid, size, qty = available[size_box.get()]
        try:
            count = int(amount.get())
        except ValueError:
            raise ValueError('Количество должно быть целым числом')
        old = cart.get(sid, (None, None, 0, None))[2]
        if count <= 0 or count + old > qty:
            raise ValueError('Количество превышает остаток или меньше единицы')
        cart[sid] = (f'{brand} {name}', size, old + count, price)
        refresh_cart()
        win.destroy()
        messagebox.showinfo('Корзина', 'Товар добавлен')

    ttk.Button(win, text='В корзину', command=add, state='normal' if available else 'disabled').pack(pady=10)
    win.transient(root)
    win.grab_set()


def refresh_cart():
    clear(cart_tree)
    total = Decimal(0)
    for sid, (name, size, count, price) in cart.items():
        total += price * count
        cart_tree.insert('', 'end', iid=str(sid), values=(name, size, count, money(price), money(price * count)))
    total_label.configure(text=f'Итого: {money(total)} руб.')


def remove_cart():
    del cart[selected(cart_tree)]
    refresh_cart()


def checkout():
    if not cart:
        raise ValueError('Корзина пуста')
    uid = customers.get(customer.get(), user_id) if role in ('admin', 'manager') else user_id
    if not messagebox.askyesno('Заказ', 'Подтвердить оформление заказа?'):
        return
    with closing(get_connection()) as conn, conn:
        with conn.cursor() as cur:
            cur.execute('INSERT INTO orders (user_id) VALUES (%s) RETURNING order_id', (uid,))
            oid = cur.fetchone()[0]
            for sid in sorted(cart):
                count = cart[sid][2]
                cur.execute('UPDATE stock_items SET quantity = quantity - %s WHERE stock_item_id = %s AND quantity >= %s RETURNING product_id', (count, sid, count))
                row = cur.fetchone()
                if row is None:
                    raise ValueError('Недостаточно товара на складе')
                cur.execute(f'SELECT {PRICE} FROM products p WHERE product_id = %s', (row[0],))
                price = cur.fetchone()[0]
                if price != cart[sid][3]:
                    raise ValueError('Цена изменилась. Удалите позицию и добавьте её заново.')
                cur.execute('INSERT INTO order_items (order_id, stock_item_id, quantity, unit_price) VALUES (%s, %s, %s, %s)', (oid, sid, count, price))
    cart.clear()
    refresh_cart()
    refresh_catalog()
    refresh_orders()
    messagebox.showinfo('Заказ', f'Заказ №{oid} оформлен')


def require_staff(admin=False):
    if role not in (('admin',) if admin else ('admin', 'manager')):
        raise ValueError('Недостаточно прав')


def refresh_orders():
    if orders_tree is None:
        return
    require_staff()
    rows = query("""SELECT o.order_id, o.order_date, concat_ws(' ', u.last_name, u.first_name, u.middle_name),
        COALESCE((SELECT SUM(quantity * unit_price) FROM order_items WHERE order_id = o.order_id), 0)
        FROM orders o JOIN users u USING(user_id) ORDER BY o.order_id DESC""")
    clear(orders_tree)
    for oid, day, name, total in rows:
        orders_tree.insert('', 'end', iid=str(oid), values=(oid, day, name, money(total)))


def open_order(*args):
    require_staff()
    oid = selected(orders_tree)
    win = tk.Toplevel(root)
    win.title(f'Заказ №{oid}')
    win.geometry('850x420')
    total = ttk.Label(win)
    total.pack(anchor='e', padx=10, pady=5)
    bar = ttk.Frame(win)
    bar.pack(fill='x')
    tree = table(win, [('Товар', 200), ('Размер', 80), ('Количество', 100), ('Цена', 100), ('Сумма', 110)])

    def refresh():
        rows = query("""SELECT oi.order_item_id, p.manufacturer || ' ' || p.name, s.size_value,
            oi.quantity, oi.unit_price, oi.quantity * oi.unit_price
            FROM order_items oi JOIN stock_items st USING(stock_item_id)
            JOIN products p USING(product_id) JOIN sizes s USING(size_id)
            WHERE oi.order_id = %s ORDER BY oi.order_item_id""", (oid,))
        clear(tree)
        for item, name, size, qty, price, subtotal in rows:
            tree.insert('', 'end', iid=str(item), values=(name, size, qty, money(price), money(subtotal)))
        total.configure(text=f'Итого: {money(sum((r[-1] for r in rows), Decimal(0)))} руб.')

    @safe
    def remove():
        require_staff(admin=True)
        item = selected(tree)
        if not messagebox.askyesno('Удаление', 'Удалить позицию и вернуть товар на склад?', parent=win):
            return
        with closing(get_connection()) as conn, conn:
            with conn.cursor() as cur:
                cur.execute('SELECT order_id FROM orders WHERE order_id = %s FOR UPDATE', (oid,))
                cur.execute('DELETE FROM order_items WHERE order_item_id = %s AND order_id = %s RETURNING stock_item_id, quantity', (item, oid))
                row = cur.fetchone()
                if not row:
                    raise ValueError('Позиция не найдена')
                cur.execute('UPDATE stock_items SET quantity = quantity + %s WHERE stock_item_id = %s', (row[1], row[0]))
        refresh()
        refresh_orders()
        refresh_catalog()

    if role == 'admin':
        ttk.Button(bar, text='Удалить позицию', command=remove).pack(side='left', padx=5)
    refresh()
    win.transient(root)
    win.grab_set()


def delete_order():
    require_staff()
    oid = selected(orders_tree)
    if not messagebox.askyesno('Удаление', f'Удалить заказ №{oid} и вернуть товары на склад?'):
        return
    with closing(get_connection()) as conn, conn:
        with conn.cursor() as cur:
            cur.execute('SELECT order_id FROM orders WHERE order_id = %s FOR UPDATE', (oid,))
            if not cur.fetchone():
                raise ValueError('Заказ не найден')
            cur.execute('DELETE FROM order_items WHERE order_id = %s RETURNING stock_item_id, quantity', (oid,))
            for sid, qty in sorted(cur.fetchall()):
                cur.execute('UPDATE stock_items SET quantity = quantity + %s WHERE stock_item_id = %s', (qty, sid))
            cur.execute('DELETE FROM orders WHERE order_id = %s', (oid,))
    refresh_orders()
    refresh_catalog()
    messagebox.showinfo('Заказы', 'Заказ удалён')


def edit_date():
    require_staff(admin=True)
    oid = selected(orders_tree)
    value = simpledialog.askstring('Дата заказа', 'Введите дату ГГГГ-ММ-ДД', initialvalue=str(orders_tree.item(str(oid), 'values')[1]), parent=root)
    if value is None:
        return
    try:
        day = date.fromisoformat(value)
    except ValueError:
        raise ValueError('Неверная дата. Используйте ГГГГ-ММ-ДД')
    with closing(get_connection()) as conn, conn:
        with conn.cursor() as cur:
            cur.execute('UPDATE orders SET order_date = %s WHERE order_id = %s', (day, oid))
    refresh_orders()
    refresh_catalog()
    messagebox.showinfo('Заказы', 'Дата изменена')


if __name__ == '__main__':
    root = tk.Tk()
    root.title('Чудо Обувь — Менеджер заказов')
    root.geometry('1150x700')
    root.minsize(900, 500)
    ttk.Style().configure('Treeview', rowheight=28)
    ttk.Style().configure('Catalog.Treeview', rowheight=68)
    show_login()
    root.mainloop()
