from flet import *
import sqlite3
import hashlib
import smtplib
from email.mime.text import MIMEText
import random
import string
from datetime import datetime, timedelta
import flet as ft


class Database:
    def __init__(self):
        self.conn = sqlite3.connect('debt.db', check_same_thread=False)
        self.cursor = self.conn.cursor()
        self.create_tables()

    def create_tables(self):
        self.cursor.execute('''CREATE TABLE IF NOT EXISTS debt(
               id INTEGER PRIMARY KEY AUTOINCREMENT,
               lname TEXT, ldate_send TEXT, lmoney TEXT,
               ltreason TEXT, ltime TEXT, ldate_up TEXT)''')
        self.cursor.execute('''CREATE TABLE IF NOT EXISTS users(
               id INTEGER PRIMARY KEY AUTOINCREMENT,
               username TEXT UNIQUE, email TEXT UNIQUE, password TEXT,
               reset_token TEXT, token_expiry TEXT)''')
        self.conn.commit()

    def add_item(self, lname, ldate_send, lmoney, ltreason, ltime, ldate_up):
        self.cursor.execute('''INSERT INTO debt(lname, ldate_send, lmoney, ltreason, ltime, ldate_up)
            VALUES(?, ?, ?, ?, ?, ?)''',
            (lname.value, ldate_send.value, lmoney.value, ltreason.value, ltime.value, ldate_up.value))
        self.conn.commit()

    def get_all_items(self):
        self.cursor.execute('SELECT * FROM debt')
        return self.cursor.fetchall()

    def update_item(self, id, lname, ldate_send, lmoney, ltreason, ltime, ldate_up):
        self.cursor.execute('''UPDATE debt SET lname=?, ldate_send=?, lmoney=?, ltreason=?, ltime=?, ldate_up=? WHERE id=?''',
            (lname, ldate_send, lmoney, ltreason, ltime, ldate_up, id))
        self.conn.commit()

    def delete_item(self, id):
        self.cursor.execute('DELETE FROM debt WHERE id=?', (id,))
        self.conn.commit()

    def register_user(self, username, email, password):
        hashed = hashlib.sha256(password.encode()).hexdigest()
        try:
            self.cursor.execute('INSERT INTO users(username, email, password) VALUES(?, ?, ?)',
                (username, email, hashed))
            self.conn.commit()
            return True
        except sqlite3.IntegrityError:
            return False

    def login_user(self, username, password):
        hashed = hashlib.sha256(password.encode()).hexdigest()
        self.cursor.execute('SELECT id, username FROM users WHERE username=? AND password=?',
            (username, hashed))
        return self.cursor.fetchone()

    def set_reset_token(self, email, token):
        expiry = datetime.now() + timedelta(hours=1)
        self.cursor.execute('UPDATE users SET reset_token=?, token_expiry=? WHERE email=?',
            (token, expiry.strftime("%Y-%m-%d %H:%M:%S"), email))
        self.conn.commit()

    def get_user_by_token(self, token):
        self.cursor.execute('''SELECT id, username, email FROM users 
            WHERE reset_token=? AND token_expiry > datetime('now')''', (token,))
        return self.cursor.fetchone()

    def update_password(self, user_id, new_password):
        hashed = hashlib.sha256(new_password.encode()).hexdigest()
        self.cursor.execute('UPDATE users SET password=?, reset_token=NULL, token_expiry=NULL WHERE id=?',
            (hashed, user_id))
        self.conn.commit()


class EmailService:
    @staticmethod
    def send_reset_email(email, token):
        msg = MIMEText(f"استخدم هذا الرابط لإعادة تعيين كلمة المرور: http://yourapp.com/reset?token={token}")
        msg['Subject'] = 'إعادة تعيين كلمة المرور'
        msg['From'] = 'noreply@yourapp.com'
        msg['To'] = email
        try:
            with smtplib.SMTP('smtp.example.com', 587) as server:
                server.login('your_email@example.com', 'your_password')
                server.send_message(msg)
            return True
        except Exception as e:
            print(f"Error sending email: {e}")
            return False


class CardWidget:
    def __init__(self, person, on_edit=None, on_delete=None):
        id, lname, ldate_send, lmoney, ltreason, ltime, ldate_up = person

        self.edit_btn = IconButton(
            icon=Icons.EDIT,
            on_click=lambda e: on_edit(person) if on_edit else None,
            icon_color=Colors.BLUE_700
        )
        self.delete_btn = IconButton(
            icon=Icons.DELETE,
            on_click=lambda e: on_delete(id) if on_delete else None,
            icon_color=Colors.RED_700
        )

        self.card = Card(
            elevation=8,
            content=Container(
                content=Column([
                    Text(f" الرقم: {id}", weight=FontWeight.BOLD, size=20),
                    Text(f"الاسم: {lname}", size=18),
                    Divider(height=1),
                    Text(f"تاريخ الاستدانة: {ldate_send}", size=16),
                    Text(f"المبلغ: {lmoney} دج", size=16),
                    Text(f"السبب: {ltreason}", size=16),
                    Text(f"المدة المتوقعة: {ltime}", size=16),
                    Text(f"تاريخ التأكيد: {ldate_up}", size=16),
                    Row([self.edit_btn, self.delete_btn], spacing=5),
                ], spacing=8, alignment=MainAxisAlignment.START, expand=True),
                padding=15,
                border_radius=30,
                bgcolor='#ACFF7A',
                rtl=True,
            ),
            margin=Margin.symmetric(horizontal=10, vertical=5),
            bgcolor=Colors.with_opacity(0.05, color=Colors.SURFACE_CONTAINER_HIGHEST),
            shadow_color=Colors.with_opacity(0.1, color=Colors.ON_SURFACE_VARIANT),
        )


# ========== 页面类 ==========
class LoginPage:
    def __init__(self, page, db):
        self.page = page
        self.db = db
        self.primary_color = "#00E6CF"
        self.secondary_color = "#1300E6"
        self.error_color = "#FA0011"

        self.username = TextField(
            label="اسم المستخدم",
            border={
                ControlState.DEFAULT: OutlineInputBorder(side=BorderSide(color=self.primary_color)),
                ControlState.FOCUSED: OutlineInputBorder(side=BorderSide(color=self.secondary_color)),
            },
            text_size=16, width=300, icon=Icons.PERSON, rtl=True
        )
        self.password = TextField(
            label="كلمة المرور", password=True, can_reveal_password=True,
            border={
                ControlState.DEFAULT: OutlineInputBorder(side=BorderSide(color=self.primary_color)),
                ControlState.FOCUSED: OutlineInputBorder(side=BorderSide(color=self.secondary_color)),
            },
            text_size=16, width=300, icon=Icons.PASSWORD, rtl=True
        )
        self.error_text = Text("", color=self.error_color)

        self.view = View(
            route="/",
            controls=[
                Container(
                    content=Column([
                        Text("تسجيل الدخول", size=24, weight=FontWeight.BOLD),
                        self.username,
                        self.password,
                        Button(content="تسجيل الدخول", on_click=self.login_clicked,
                               bgcolor=self.primary_color, color=Colors.WHITE),
                        TextButton("إنشاء حساب جديد", on_click=lambda e: page.navigate("/register"),
                                   style=ButtonStyle(color=self.secondary_color)),
                        TextButton("نسيت كلمة المرور؟", on_click=lambda e: page.navigate("/forgot-password"),
                                   style=ButtonStyle(color=self.error_color)),
                        self.error_text,
                        Text('Develeper: Boudadi.Mekki.GST99', size=15)
                    ], spacing=20, horizontal_alignment=CrossAxisAlignment.CENTER),
                    padding=20, alignment=Alignment.CENTER
                )
            ],
            bgcolor=Colors.with_opacity(0.95, Colors.GREY_50),
            vertical_alignment=MainAxisAlignment.CENTER,
            horizontal_alignment=CrossAxisAlignment.CENTER
        )

    def login_clicked(self, e):
        user = self.db.login_user(self.username.value, self.password.value)
        if user:
            self.page.session.store.set("user_id", user[0])
            self.page.session.store.set("username", user[1])
            self.page.navigate("/home")
        else:
            self.error_text.value = "اسم المستخدم أو كلمة المرور غير صحيحة"
            self.page.update()


class RegisterPage:
    def __init__(self, page, db):
        self.page = page
        self.db = db
        self.username = TextField(label="اسم المستخدم", width=300)
        self.email = TextField(label="البريد الإلكتروني", width=300)
        self.password = TextField(label="كلمة المرور", password=True, width=300, can_reveal_password=True)
        self.confirm_password = TextField(label="تأكيد كلمة المرور", password=True, width=300, can_reveal_password=True)
        self.error_text = Text("", color=Colors.RED)

        self.view = View(
            route="/register",
            controls=[
                Container(
                    content=Column([
                        Text("إنشاء حساب جديد", size=24, weight=FontWeight.BOLD),
                        self.username, self.email, self.password, self.confirm_password,
                        Button(content="تسجيل", on_click=self.register_clicked, bgcolor="#4a6fa5"),
                        TextButton("لديك حساب؟ تسجيل الدخول", on_click=lambda e: page.navigate("/")),
                        self.error_text
                    ], spacing=20, horizontal_alignment=CrossAxisAlignment.CENTER),
                    padding=20, alignment=Alignment.CENTER
                )
            ],
            bgcolor=Colors.with_opacity(0.95, Colors.GREY_50)
        )

    def register_clicked(self, e):
        if self.password.value != self.confirm_password.value:
            self.error_text.value = "كلمات المرور غير متطابقة"
            self.page.update()
            return
        if len(self.password.value) < 6:
            self.error_text.value = "كلمة المرور يجب أن تكون 6 أحرف على الأقل"
            self.page.update()
            return
        if self.db.register_user(self.username.value, self.email.value, self.password.value):
            self.page.navigate("/")
        else:
            self.error_text.value = "اسم المستخدم أو البريد الإلكتروني موجود بالفعل"
            self.page.update()


class ForgotPasswordPage:
    def __init__(self, page, db):
        self.page = page
        self.db = db
        self.email = TextField(label="البريد الإلكتروني", width=300)
        self.error_text = Text("", color=Colors.RED)
        self.success_text = Text("", color=Colors.GREEN)

        self.view = View(
            route="/forgot-password",
            controls=[
                Container(
                    content=Column([
                        Text("استعادة كلمة المرور", size=24, weight=FontWeight.BOLD),
                        self.email,
                        Button(content="إرسال رابط الاستعادة", on_click=self.send_reset_link, bgcolor="#4a6fa5"),
                        TextButton("العودة لتسجيل الدخول", on_click=lambda e: page.navigate("/")),
                        self.error_text, self.success_text
                    ], spacing=20, horizontal_alignment=CrossAxisAlignment.CENTER),
                    padding=20, alignment=Alignment.CENTER
                )
            ],
            bgcolor=Colors.with_opacity(0.95, Colors.GREY_50)
        )

    def send_reset_link(self, e):
        token = ''.join(random.choices(string.ascii_letters + string.digits, k=32))
        self.db.set_reset_token(self.email.value, token)
        if EmailService.send_reset_email(self.email.value, token):
            self.success_text.value = "تم إرسال رابط إعادة التعيين إلى بريدك الإلكتروني"
            self.error_text.value = ""
        else:
            self.error_text.value = "حدث خطأ أثناء إرسال البريد الإلكتروني"
        self.page.update()


class HomePage:
    def __init__(self, page, db):
        self.page = page
        self.db = db
        self.primary_color = "#05BBE0"
        self.background_color = "#B905FA"

        def make_border(color):
            return {ControlState.DEFAULT: OutlineInputBorder(side=BorderSide(color=color))}

        self.lname = TextField(label="الاسم و اللقب", width=300, border=make_border(self.primary_color), rtl=True, bgcolor=Colors.WHITE, icon=Icons.PERSON)
        self.ldate_send = TextField(label="تاريخ الادانة", width=300, border=make_border(self.primary_color), rtl=True, bgcolor=Colors.WHITE, icon=Icons.EDIT_CALENDAR_ROUNDED)
        self.lmoney = TextField(label="القيمة بالدينار", width=300, border=make_border(self.primary_color), rtl=True, bgcolor=Colors.WHITE, icon=Icons.ATTACH_MONEY_OUTLINED)
        self.ltreason = TextField(label="سبب التدين", width=300, border=make_border(self.primary_color), rtl=True, bgcolor=Colors.WHITE, icon=Icons.ADD_BUSINESS_ROUNDED)
        self.ltime = TextField(label="تاريخ الدفع", width=300, border=make_border(self.primary_color), rtl=True, bgcolor=Colors.WHITE, icon=Icons.ALARM_SHARP)
        self.ldate_up = TextField(label="رقم الهاتف", width=300, border=make_border(self.primary_color), rtl=True, bgcolor=Colors.WHITE, icon=Icons.CONTACT_PHONE)

        self.new_add = Button(content='اضافة شخص جديد', on_click=self.add_new)
        self.show_add = Button(content='صفحة العرض', on_click=lambda _: page.navigate('/cards'), bgcolor=self.primary_color, color=Colors.WHITE)
        self.clear_fields = Button(content='افراغ الحقول', on_click=self.clear_empty, bgcolor=Colors.GREY_400)
        self.logout_btn = IconButton(icon=Icons.LOGOUT, on_click=lambda e: self.logout(), icon_color=Colors.RED_700)

        self.view = View(
            route="/home",
            controls=[
                AppBar(title=Text("إدارة الديون", color=Colors.WHITE, rtl=True),
                       bgcolor=self.primary_color, actions=[self.logout_btn]),
                Container(
                    content=Column([
                        Text("إضافة مدين جديد", size=20, weight=FontWeight.BOLD),
                        self.lname, self.ldate_send, self.lmoney, self.ltreason, self.ltime, self.ldate_up,
                        Row([self.new_add, self.show_add], spacing=20),
                        self.clear_fields
                    ], spacing=15, scroll=ScrollMode.AUTO, expand=True),
                    padding=20, bgcolor=self.background_color, expand=True, rtl=True
                )
            ]
        )

    def add_new(self, e):
        try:
            self.db.add_item(self.lname, self.ldate_send, self.lmoney, self.ltreason, self.ltime, self.ldate_up)
            self.clear_empty(e)
            self.page.snack_bar = SnackBar(Text("تمت إضافة المدين بنجاح!"))
            self.page.snack_bar.open = True
        except Exception as ex:
            self.page.snack_bar = SnackBar(Text(f"حدث خطأ: {str(ex)}"))
            self.page.snack_bar.open = True
        self.page.update()

    def clear_empty(self, e):
        for f in [self.lname, self.ldate_send, self.lmoney, self.ltreason, self.ltime, self.ldate_up]:
            f.value = ""
        self.page.update()

    def logout(self):
        self.page.session.store.clear()
        self.page.navigate("/")


class CardsPage:
    def __init__(self, page, db):
        self.page = page
        self.db = db
        self.editing_id = None
        self.primary_color = "#1ACDFF"
        self.background_color = "#121212"

        self.edit_fields = {}
        for key, label in [("lname", "الاسم و اللقب"), ("ldate_send", "تاريخ الادانة"),
                           ("lmoney", "القيمة بالدينار"), ("ltreason", "سبب التدين"),
                           ("ltime", "مدة الارجاع"), ("ldate_up", "تاريخ الارجاع")]:
            self.edit_fields[key] = TextField(label=label, width=300, bgcolor=Colors.WHITE, rtl=True, visible=False)

        self.save_edit_btn = Button(content="حفظ التعديلات", on_click=self.save_edit, bgcolor=self.primary_color, color=Colors.WHITE, visible=False)
        self.cancel_edit_btn = Button(content="إلغاء", on_click=self.cancel_edit, bgcolor=Colors.GREY_400, visible=False)
        self.back_btn = Button(content="العودة للصفحة الرئيسية", on_click=lambda _: page.navigate("/home"), bgcolor=self.primary_color, color=Colors.WHITE)

        self.search_field = TextField(
            label="ابحث بالاسم", bgcolor=Colors.WHITE, on_change=self.filter_cards, width=300, rtl=True,
            border={ControlState.DEFAULT: OutlineInputBorder(side=BorderSide(color=self.primary_color))},
            suffix_icon=Icons.SEARCH
        )

        self.cards_column = Column(scroll=ScrollMode.AUTO, expand=True)
        self.refresh_cards()

        self.view = View(
            route="/cards",
            controls=[
                AppBar(self.back_btn, title=Text("قائمة المدينين", color='#FA0011'), bgcolor=self.primary_color, rtl=True),
                Container(
                    content=Column([
                        self.search_field,
                        Row([self.edit_fields["lname"], self.edit_fields["ldate_send"], self.edit_fields["lmoney"]], wrap=True),
                        Row([self.edit_fields["ltreason"], self.edit_fields["ltime"], self.edit_fields["ldate_up"]], wrap=True),
                        Row([self.save_edit_btn, self.cancel_edit_btn], spacing=20),
                        self.cards_column,
                        self.back_btn
                    ], spacing=20, expand=True),
                    padding=20, bgcolor=self.background_color, expand=True
                )
            ]
        )

    def refresh_cards(self, filter_text=None):
        self.cards_column.controls.clear()
        for person in self.db.get_all_items():
            if filter_text and filter_text.lower() not in person[1].lower():
                continue
            card = CardWidget(person, on_edit=self.start_edit, on_delete=self.delete_card)
            self.cards_column.controls.append(card.card)
        self.page.update()

    def filter_cards(self, e):
        self.refresh_cards(self.search_field.value)

    def start_edit(self, person):
        self.editing_id = person[0]
        for i, key in enumerate(["lname", "ldate_send", "lmoney", "ltreason", "ltime", "ldate_up"]):
            self.edit_fields[key].value = person[i + 1]
            self.edit_fields[key].visible = True
        self.save_edit_btn.visible = True
        self.cancel_edit_btn.visible = True
        self.page.update()

    def save_edit(self, e):
        self.db.update_item(self.editing_id, *[self.edit_fields[k].value for k in
            ["lname", "ldate_send", "lmoney", "ltreason", "ltime", "ldate_up"]])
        self.cancel_edit(e)
        self.refresh_cards()
        self.page.snack_bar = SnackBar(Text("تم تحديث البيانات بنجاح!"))
        self.page.snack_bar.open = True
        self.page.update()

    def cancel_edit(self, e):
        self.editing_id = None
        for f in self.edit_fields.values():
            f.value = ""
            f.visible = False
        self.save_edit_btn.visible = False
        self.cancel_edit_btn.visible = False
        self.page.update()

    def delete_card(self, card_id):
        self.db.delete_item(card_id)
        self.refresh_cards()
        self.page.snack_bar = SnackBar(Text("تم حذف المدين بنجاح!"))
        self.page.snack_bar.open = True
        self.page.update()


# ========== main ==========
async def main(page: Page):
    page.title = "تطبيق إدارة الديون"
    page.window.width = 600
    page.window.height = 900
    page.window.min_width = 600
    page.window.min_height = 400
    page.theme_mode = ThemeMode.LIGHT
    page.fonts = {"CustomFont": "fonts/NotoNaskhArabic-Regular.ttf"}
    page.theme = Theme(font_family="CustomFont")

    db = Database()

    async def route_change(e):
        page.views.clear()
        route = page.route

        if route in ("/", "/login"):
            page.views.append(LoginPage(page, db).view)
        elif route == "/register":
            page.views.append(RegisterPage(page, db).view)
        elif route == "/forgot-password":
            page.views.append(ForgotPasswordPage(page, db).view)
        elif route == "/home":
            if not page.session.store.get("user_id"):
                await page.push_route("/")
                return
            page.views.append(HomePage(page, db).view)
        elif route == "/cards":
            if not page.session.store.get("user_id"):
                await page.push_route("/")
                return
            page.views.append(CardsPage(page, db).view)

        page.update()

    page.on_route_change = route_change
    page.navigate("/login")


ft.run(main)
