#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
╔══════════════════════════════════════════════════════╗
║          SİTE YÖNETİM SİSTEMİ  v1.0                 ║
║    Modern Apartman / Site Yönetim Uygulaması         ║
╚══════════════════════════════════════════════════════╝
"""

import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
import hashlib
import os
import locale
from datetime import datetime, date, timedelta
import calendar

try:
    from PIL import Image, ImageDraw, ImageFont, ImageTk
    HAS_PIL = True
except ImportError:
    HAS_PIL = False

locale.setlocale(locale.LC_ALL, 'tr_TR.UTF-8')
# ─────────────────────────────────────────────────────────────────
# RENK PALETİ
# ─────────────────────────────────────────────────────────────────
BG      = "#0D1117"
SURF    = "#161B22"
CARD    = "#1C2230"
CARD2   = "#21293D"
SB      = "#0B0E18"
SBSEL   = "#1A2744"
SBHOV   = "#131A2F"
PRI     = "#4C8EFF"
PRI2    = "#3A70D0"
ACC     = "#9B59F0"
OK      = "#2ECC71"
WARN    = "#F0A500"
ERR     = "#E74C3C"
INFO    = "#17A2B8"
TXT     = "#E8EEFF"
TXT2    = "#8892B0"
TXT3    = "#4A5568"
BOR     = "#1E2845"
BOR2    = "#2A3457"
INPBG   = "#0D1117"
INPBOR  = "#2A3457"
TH      = "#0B0E18"
TR1     = "#0D1117"
TR2     = "#111520"
TSEL    = "#1B2F55"
FN      = "Segoe UI"

# ─────────────────────────────────────────────────────────────────
# VERİTABANI
# ─────────────────────────────────────────────────────────────────
class Database:
    def __init__(self, path="site_yonetim.db"):
        self.path = path
        self.conn = sqlite3.connect(path)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys = ON")
        self._init()

    def _q(self, sql, params=()):
        cur = self.conn.execute(sql, params)
        self.conn.commit()
        return cur

    def _init(self):
        sql_list = [
            """CREATE TABLE IF NOT EXISTS kullanicilar (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                kullanici_adi TEXT UNIQUE NOT NULL,
                sifre_hash TEXT NOT NULL,
                ad_soyad TEXT NOT NULL,
                rol TEXT DEFAULT 'sakin',
                telefon TEXT,
                email TEXT,
                aktif INTEGER DEFAULT 1,
                olusturma TEXT DEFAULT (datetime('now','localtime'))
            )""",
            """CREATE TABLE IF NOT EXISTS daireler (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                blok TEXT DEFAULT 'A',
                daire_no TEXT NOT NULL,
                kat INTEGER DEFAULT 0,
                tip TEXT DEFAULT '2+1',
                metrekare REAL DEFAULT 0,
                aciklama TEXT,
                olusturma TEXT DEFAULT (datetime('now','localtime'))
            )""",
            """CREATE TABLE IF NOT EXISTS sakinler (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                daire_id INTEGER REFERENCES daireler(id) ON DELETE SET NULL,
                ad TEXT NOT NULL,
                soyad TEXT NOT NULL,
                tc_kimlik TEXT,
                telefon TEXT,
                email TEXT,
                tipi TEXT DEFAULT 'malik',
                giris_tarihi TEXT,
                cikis_tarihi TEXT,
                aktif INTEGER DEFAULT 1,
                notlar TEXT,
                olusturma TEXT DEFAULT (datetime('now','localtime'))
            )""",
            """CREATE TABLE IF NOT EXISTS aidat_tanimlari (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                yil INTEGER NOT NULL,
                ay INTEGER NOT NULL,
                tutar REAL NOT NULL,
                son_odeme_gunu INTEGER DEFAULT 10,
                aciklama TEXT,
                olusturma TEXT DEFAULT (datetime('now','localtime'))
            )""",
            """CREATE TABLE IF NOT EXISTS odemeler (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                daire_id INTEGER REFERENCES daireler(id),
                aidat_id INTEGER REFERENCES aidat_tanimlari(id),
                tutar REAL NOT NULL,
                odeme_tarihi TEXT NOT NULL,
                odeme_yontemi TEXT DEFAULT 'Nakit',
                makbuz_no TEXT,
                notlar TEXT,
                kullanici_id INTEGER REFERENCES kullanicilar(id),
                olusturma TEXT DEFAULT (datetime('now','localtime'))
            )""",
            """CREATE TABLE IF NOT EXISTS harcama_kategorileri (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ad TEXT NOT NULL,
                ikon TEXT DEFAULT '📦',
                renk TEXT DEFAULT '#4C8EFF'
            )""",
            """CREATE TABLE IF NOT EXISTS harcamalar (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                kategori_id INTEGER REFERENCES harcama_kategorileri(id),
                tutar REAL NOT NULL,
                tarih TEXT NOT NULL,
                aciklama TEXT,
                belge_no TEXT,
                kullanici_id INTEGER REFERENCES kullanicilar(id),
                olusturma TEXT DEFAULT (datetime('now','localtime'))
            )""",
            """CREATE TABLE IF NOT EXISTS duyurular (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                baslik TEXT NOT NULL,
                icerik TEXT,
                onem TEXT DEFAULT 'normal',
                kullanici_id INTEGER REFERENCES kullanicilar(id),
                olusturma TEXT DEFAULT (datetime('now','localtime'))
            )""",
        ]
        for s in sql_list:
            self._q(s)
        self._seed()

    def _seed(self):
        # Admin kullanıcı
        if not list(self._q("SELECT id FROM kullanicilar WHERE rol='admin'")):
            self._q("INSERT INTO kullanicilar (kullanici_adi,sifre_hash,ad_soyad,rol) VALUES (?,?,?,?)",
                    ("admin", self._hash("admin123"), "Site Yöneticisi", "admin"))
        # Harcama kategorileri
        if not list(self._q("SELECT id FROM harcama_kategorileri")):
            cats = [
                ("Temizlik", "🧹", "#2ECC71"),
                ("Elektrik", "⚡", "#F0A500"),
                ("Su", "💧", "#17A2B8"),
                ("Güvenlik", "🔒", "#E74C3C"),
                ("Asansör", "🔧", "#9B59F0"),
                ("Bahçe", "🌿", "#27AE60"),
                ("Genel Bakım", "🛠", "#4C8EFF"),
                ("Diğer", "📦", "#8892B0"),
            ]
            for c in cats:
                self._q("INSERT INTO harcama_kategorileri (ad,ikon,renk) VALUES (?,?,?)", c)

    def _hash(self, pw):
        return hashlib.sha256(pw.encode()).hexdigest()

    # ── KULLANICI ──────────────────────────────────
    def login(self, uname, pw):
        row = self._q("SELECT * FROM kullanicilar WHERE kullanici_adi=? AND aktif=1", (uname,)).fetchone()
        if row and row["sifre_hash"] == self._hash(pw):
            return dict(row)
        return None

    def get_kullanicilar(self):
        return [dict(r) for r in self._q("SELECT * FROM kullanicilar ORDER BY ad_soyad")]

    def add_kullanici(self, d):
        self._q("INSERT INTO kullanicilar (kullanici_adi,sifre_hash,ad_soyad,rol,telefon,email) VALUES (?,?,?,?,?,?)",
                (d["kullanici_adi"], self._hash(d["sifre"]), d["ad_soyad"], d["rol"], d.get("telefon",""), d.get("email","")))

    def update_kullanici(self, id, d):
        if d.get("sifre"):
            self._q("UPDATE kullanicilar SET ad_soyad=?,rol=?,telefon=?,email=?,sifre_hash=? WHERE id=?",
                    (d["ad_soyad"], d["rol"], d.get("telefon",""), d.get("email",""), self._hash(d["sifre"]), id))
        else:
            self._q("UPDATE kullanicilar SET ad_soyad=?,rol=?,telefon=?,email=? WHERE id=?",
                    (d["ad_soyad"], d["rol"], d.get("telefon",""), d.get("email",""), id))

    def toggle_kullanici(self, id, aktif):
        self._q("UPDATE kullanicilar SET aktif=? WHERE id=?", (aktif, id))

    # ── DAİRE ──────────────────────────────────────
    def get_daireler(self):
        return [dict(r) for r in self._q(
            "SELECT d.*, s.ad||' '||s.soyad as sakin_adi FROM daireler d "
            "LEFT JOIN sakinler s ON s.daire_id=d.id AND s.aktif=1 ORDER BY d.blok, d.daire_no")]

    def get_daire_list(self):
        return [dict(r) for r in self._q("SELECT id, blok||' Blok - '||daire_no as label FROM daireler ORDER BY blok, daire_no")]

    def add_daire(self, d):
        self._q("INSERT INTO daireler (blok,daire_no,kat,tip,metrekare,aciklama) VALUES (?,?,?,?,?,?)",
                (d["blok"], d["daire_no"], d["kat"], d["tip"], d.get("metrekare", 0), d.get("aciklama", "")))

    def update_daire(self, id, d):
        self._q("UPDATE daireler SET blok=?,daire_no=?,kat=?,tip=?,metrekare=?,aciklama=? WHERE id=?",
                (d["blok"], d["daire_no"], d["kat"], d["tip"], d.get("metrekare", 0), d.get("aciklama", ""), id))

    def delete_daire(self, id):
        self._q("DELETE FROM daireler WHERE id=?", (id,))

    # ── SAKİN ──────────────────────────────────────
    def get_sakinler(self):
        return [dict(r) for r in self._q(
            "SELECT s.*, d.blok||' Blok - '||d.daire_no as daire_label "
            "FROM sakinler s LEFT JOIN daireler d ON d.id=s.daire_id ORDER BY s.aktif DESC, s.ad")]

    def add_sakin(self, d):
        self._q("INSERT INTO sakinler (daire_id,ad,soyad,tc_kimlik,telefon,email,tipi,giris_tarihi,notlar) VALUES (?,?,?,?,?,?,?,?,?)",
                (d.get("daire_id"), d["ad"], d["soyad"], d.get("tc_kimlik",""), d.get("telefon",""), d.get("email",""),
                 d["tipi"], d.get("giris_tarihi",""), d.get("notlar","")))

    def update_sakin(self, id, d):
        self._q("UPDATE sakinler SET daire_id=?,ad=?,soyad=?,tc_kimlik=?,telefon=?,email=?,tipi=?,giris_tarihi=?,notlar=? WHERE id=?",
                (d.get("daire_id"), d["ad"], d["soyad"], d.get("tc_kimlik",""), d.get("telefon",""), d.get("email",""),
                 d["tipi"], d.get("giris_tarihi",""), d.get("notlar",""), id))

    def toggle_sakin(self, id, aktif):
        self._q("UPDATE sakinler SET aktif=? WHERE id=?", (aktif, id))

    # ── AİDAT ──────────────────────────────────────
    def get_aidat_tanimlari(self):
        return [dict(r) for r in self._q("SELECT * FROM aidat_tanimlari ORDER BY yil DESC, ay DESC")]

    def add_aidat_tanim(self, d):
        self._q("INSERT INTO aidat_tanimlari (yil,ay,tutar,son_odeme_gunu,aciklama) VALUES (?,?,?,?,?)",
                (d["yil"], d["ay"], d["tutar"], d.get("son_odeme_gunu", 10), d.get("aciklama","")))

    def delete_aidat_tanim(self, id):
        self._q("DELETE FROM aidat_tanimlari WHERE id=?", (id,))

    # ── ÖDEME ──────────────────────────────────────
    def get_odemeler(self, limit=None):
        sql = ("SELECT o.*, d.blok||' Blok '||d.daire_no as daire_label, "
               "a.yil||'-'||printf('%02d',a.ay) as aidat_donem "
               "FROM odemeler o "
               "JOIN daireler d ON d.id=o.daire_id "
               "JOIN aidat_tanimlari a ON a.id=o.aidat_id "
               "ORDER BY o.odeme_tarihi DESC")
        if limit:
            sql += f" LIMIT {limit}"
        return [dict(r) for r in self._q(sql)]

    def add_odeme(self, d):
        self._q("INSERT INTO odemeler (daire_id,aidat_id,tutar,odeme_tarihi,odeme_yontemi,makbuz_no,notlar,kullanici_id) VALUES (?,?,?,?,?,?,?,?)",
                (d["daire_id"], d["aidat_id"], d["tutar"], d["odeme_tarihi"],
                 d.get("odeme_yontemi","Nakit"), d.get("makbuz_no",""), d.get("notlar",""), d.get("kullanici_id")))

    def delete_odeme(self, id):
        self._q("DELETE FROM odemeler WHERE id=?", (id,))

    def odeme_var_mi(self, daire_id, aidat_id):
        r = self._q("SELECT id FROM odemeler WHERE daire_id=? AND aidat_id=?", (daire_id, aidat_id)).fetchone()
        return r is not None

    # ── GECİKME ────────────────────────────────────
    def get_gecikmeler(self):
        results = []
        daireler = [dict(r) for r in self._q("SELECT * FROM daireler")]
        tanimlar = [dict(r) for r in self._q("SELECT * FROM aidat_tanimlari ORDER BY yil DESC, ay DESC")]
        today = date.today()
        for t in tanimlar:
            son_gun = date(t["yil"], t["ay"], min(t["son_odeme_gunu"], calendar.monthrange(t["yil"], t["ay"])[1]))
            if son_gun >= today:
                continue
            gecikme_gun = (today - son_gun).days
            for d in daireler:
                if not self.odeme_var_mi(d["id"], t["id"]):
                    sakin = self._q(
                        "SELECT ad||' '||soyad as isim FROM sakinler WHERE daire_id=? AND aktif=1 LIMIT 1",
                        (d["id"],)).fetchone()
                    results.append({
                        "daire": f"{d['blok']} Blok - {d['daire_no']}",
                        "donem": f"{t['yil']}-{t['ay']:02d}",
                        "tutar": t["tutar"],
                        "son_gun": str(son_gun),
                        "gecikme_gun": gecikme_gun,
                        "sakin": sakin["isim"] if sakin else "-",
                        "daire_id": d["id"],
                        "aidat_id": t["id"],
                    })
        return sorted(results, key=lambda x: x["gecikme_gun"], reverse=True)

    # ── HARCAMA ────────────────────────────────────
    def get_harcama_kategorileri(self):
        return [dict(r) for r in self._q("SELECT * FROM harcama_kategorileri ORDER BY ad")]

    def get_harcamalar(self):
        return [dict(r) for r in self._q(
            "SELECT h.*, k.ad as kat_ad, k.ikon as kat_ikon, k.renk as kat_renk "
            "FROM harcamalar h JOIN harcama_kategorileri k ON k.id=h.kategori_id "
            "ORDER BY h.tarih DESC")]

    def add_harcama(self, d):
        self._q("INSERT INTO harcamalar (kategori_id,tutar,tarih,aciklama,belge_no,kullanici_id) VALUES (?,?,?,?,?,?)",
                (d["kategori_id"], d["tutar"], d["tarih"], d.get("aciklama",""), d.get("belge_no",""), d.get("kullanici_id")))

    def delete_harcama(self, id):
        self._q("DELETE FROM harcamalar WHERE id=?", (id,))

    # ── DUYURU ─────────────────────────────────────
    def get_duyurular(self):
        return [dict(r) for r in self._q(
            "SELECT du.*, k.ad_soyad as yazar FROM duyurular du "
            "LEFT JOIN kullanicilar k ON k.id=du.kullanici_id ORDER BY du.olusturma DESC")]

    def add_duyuru(self, d):
        self._q("INSERT INTO duyurular (baslik,icerik,onem,kullanici_id) VALUES (?,?,?,?)",
                (d["baslik"], d.get("icerik",""), d.get("onem","normal"), d.get("kullanici_id")))

    def delete_duyuru(self, id):
        self._q("DELETE FROM duyurular WHERE id=?", (id,))

    # ── DASHBOARD ──────────────────────────────────
    def get_dashboard(self):
        today = date.today()
        ay_bas = date(today.year, today.month, 1)
        ay_bas_str = str(ay_bas)

        toplam_daire = self._q("SELECT COUNT(*) as c FROM daireler").fetchone()["c"]
        toplam_sakin = self._q("SELECT COUNT(*) as c FROM sakinler WHERE aktif=1").fetchone()["c"]
        bu_ay_tahsilat = self._q(
            "SELECT COALESCE(SUM(tutar),0) as t FROM odemeler WHERE odeme_tarihi>=?",
            (ay_bas_str,)).fetchone()["t"]
        bu_ay_harcama = self._q(
            "SELECT COALESCE(SUM(tutar),0) as t FROM harcamalar WHERE tarih>=?",
            (ay_bas_str,)).fetchone()["t"]
        toplam_gecikme = len(self.get_gecikmeler())

        # Son 5 ödeme
        son_odemeler = self.get_odemeler(limit=5)

        # Aylık tahsilat (son 6 ay)
        aylik = []
        for i in range(5, -1, -1):
            d = today - timedelta(days=30 * i)
            bas = date(d.year, d.month, 1)
            if d.month == 12:
                bitis = date(d.year + 1, 1, 1)
            else:
                bitis = date(d.year, d.month + 1, 1)
            t = self._q("SELECT COALESCE(SUM(tutar),0) as s FROM odemeler WHERE odeme_tarihi>=? AND odeme_tarihi<?",
                        (str(bas), str(bitis))).fetchone()["s"]
            aylik.append({"ay": f"{d.year}/{d.month:02d}", "tutar": t})

        # Harcama kategorileri dağılımı
        kat_dagilim = [dict(r) for r in self._q(
            "SELECT k.ad, k.renk, COALESCE(SUM(h.tutar),0) as toplam "
            "FROM harcama_kategorileri k LEFT JOIN harcamalar h ON h.kategori_id=k.id "
            "GROUP BY k.id ORDER BY toplam DESC LIMIT 5")]

        return {
            "toplam_daire": toplam_daire,
            "toplam_sakin": toplam_sakin,
            "bu_ay_tahsilat": bu_ay_tahsilat,
            "bu_ay_harcama": bu_ay_harcama,
            "toplam_gecikme": toplam_gecikme,
            "son_odemeler": son_odemeler,
            "aylik_tahsilat": aylik,
            "kat_dagilim": kat_dagilim,
        }

    # ── RAPOR ──────────────────────────────────────
    def get_rapor(self, yil, ay):
        bas = date(yil, ay, 1)
        son_gun = calendar.monthrange(yil, ay)[1]
        bitis = date(yil, ay, son_gun)
        bas_s, bit_s = str(bas), str(bitis)

        toplam_daire = self._q("SELECT COUNT(*) as c FROM daireler").fetchone()["c"]
        odenen = self._q("SELECT COUNT(DISTINCT daire_id) as c, COALESCE(SUM(tutar),0) as t FROM odemeler "
                         "WHERE odeme_tarihi BETWEEN ? AND ?", (bas_s, bit_s)).fetchone()
        harcama = self._q("SELECT COALESCE(SUM(tutar),0) as t FROM harcamalar WHERE tarih BETWEEN ? AND ?",
                          (bas_s, bit_s)).fetchone()["t"]
        harcama_kat = [dict(r) for r in self._q(
            "SELECT k.ad, k.ikon, COALESCE(SUM(h.tutar),0) as t FROM harcama_kategorileri k "
            "LEFT JOIN harcamalar h ON h.kategori_id=k.id AND h.tarih BETWEEN ? AND ? "
            "GROUP BY k.id ORDER BY t DESC", (bas_s, bit_s))]

        odened = odenen["c"]
        return {
            "toplam_daire": toplam_daire,
            "odenen_daire": odened,
            "tahsilat": odenen["t"],
            "odenmeyen_daire": toplam_daire - odened,
            "harcama": harcama,
            "net": odenen["t"] - harcama,
            "tahsilat_orani": round((odened / toplam_daire * 100) if toplam_daire else 0, 1),
            "harcama_kategoriler": harcama_kat,
        }


# ─────────────────────────────────────────────────────────────────
# İKON OLUŞTURMA
# ─────────────────────────────────────────────────────────────────
def make_icon():
    if not HAS_PIL:
        return None
    img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # Arka plan dairesi
    d.ellipse([2, 2, 62, 62], fill="#1A2744")
    # Bina gövdesi
    d.rectangle([14, 28, 50, 56], fill="#4C8EFF")
    # Çatı
    d.polygon([(8, 28), (32, 10), (56, 28)], fill="#7CA5FF")
    # Kapı
    d.rectangle([26, 42, 38, 56], fill="#0D1117")
    # Pencereler
    for x in [17, 39]:
        d.rectangle([x, 32, x+8, 40], fill="#BFD7FF", outline="#90B8FF")
    return img


def set_icon(root):
    icon_img = make_icon()
    if icon_img and HAS_PIL:
        try:
            photo = ImageTk.PhotoImage(icon_img)
            root.iconphoto(True, photo)
            root._icon_ref = photo
        except Exception:
            pass


# ─────────────────────────────────────────────────────────────────
# TKINTER STİL YAPISI
# ─────────────────────────────────────────────────────────────────
def setup_styles():
    style = ttk.Style()
    style.theme_use("clam")

    style.configure(".", background=BG, foreground=TXT, font=(FN, 10),
                    fieldbackground=INPBG, borderwidth=0, relief="flat")
    style.configure("TFrame", background=BG)
    style.configure("TLabel", background=BG, foreground=TXT, font=(FN, 10))
    style.configure("TButton", background=PRI, foreground="#FFFFFF",
                    font=(FN, 10, "bold"), borderwidth=0, relief="flat", padding=(12, 6))
    style.map("TButton",
              background=[("active", PRI2), ("pressed", PRI2)],
              foreground=[("active", "#FFFFFF")])
    style.configure("Danger.TButton", background=ERR)
    style.map("Danger.TButton", background=[("active", "#C0392B")])
    style.configure("Success.TButton", background=OK)
    style.map("Success.TButton", background=[("active", "#27AE60")])
    style.configure("Warn.TButton", background=WARN)
    style.map("Warn.TButton", background=[("active", "#D4900A")])

    style.configure("TEntry", fieldbackground=INPBG, foreground=TXT,
                    insertcolor=TXT, borderwidth=1, relief="flat")
    style.map("TEntry", fieldbackground=[("focus", "#141C30")])
    style.configure("TCombobox", fieldbackground=INPBG, foreground=TXT,
                    selectbackground=INPBG, selectforeground=TXT,
                    arrowcolor=TXT2, borderwidth=1)
    style.map("TCombobox", fieldbackground=[("readonly", INPBG)])

    style.configure("Treeview",
                    background=TR1, foreground=TXT, fieldbackground=TR1,
                    rowheight=34, borderwidth=0, relief="flat", font=(FN, 10))
    style.configure("Treeview.Heading",
                    background=TH, foreground=TXT2, font=(FN, 9, "bold"),
                    borderwidth=0, relief="flat")
    style.map("Treeview",
              background=[("selected", TSEL)],
              foreground=[("selected", TXT)])
    style.map("Treeview.Heading",
              background=[("active", BOR)])

    style.configure("Vertical.TScrollbar",
                    background=BOR, troughcolor=BG, borderwidth=0, arrowsize=12)
    style.map("Vertical.TScrollbar", background=[("active", BOR2)])

    style.configure("TNotebook", background=SURF, borderwidth=0)
    style.configure("TNotebook.Tab", background=SURF, foreground=TXT2,
                    font=(FN, 10), padding=(16, 8))
    style.map("TNotebook.Tab",
              background=[("selected", CARD)],
              foreground=[("selected", TXT)])

    style.configure("TCheckbutton", background=BG, foreground=TXT)
    style.configure("TRadiobutton", background=BG, foreground=TXT)
    style.configure("TSpinbox", fieldbackground=INPBG, foreground=TXT,
                    buttonbackground=INPBG, borderwidth=1)


# ─────────────────────────────────────────────────────────────────
# YARDIMCI WİDGETLER
# ─────────────────────────────────────────────────────────────────
class Card(tk.Frame):
    def __init__(self, master, **kw):
        kw.setdefault("bg", CARD)
        kw.setdefault("relief", "flat")
        super().__init__(master, **kw)


class SectionTitle(tk.Label):
    def __init__(self, master, text, **kw):
        kw.setdefault("bg", BG)
        kw.setdefault("fg", TXT)
        kw.setdefault("font", (FN, 16, "bold"))
        super().__init__(master, text=text, **kw)


class SmallLabel(tk.Label):
    def __init__(self, master, text="", muted=False, **kw):
        kw.setdefault("bg", BG)
        kw["fg"] = TXT2 if muted else TXT
        kw.setdefault("font", (FN, 10))
        super().__init__(master, text=text, **kw)


def sep(parent, color=BOR, h=1, pady=8):
    f = tk.Frame(parent, bg=color, height=h)
    f.pack(fill="x", pady=pady)
    return f


def lbl(parent, text, size=10, bold=False, color=None, bg=None):
    return tk.Label(parent, text=text, bg=bg or BG,
                    fg=color or TXT, font=(FN, size, "bold" if bold else "normal"))


def entry_field(parent, var, placeholder="", width=24, show=None):
    e = ttk.Entry(parent, textvariable=var, width=width)
    if show:
        e.config(show=show)
    # Placeholder simulation
    if placeholder and not var.get():
        e.insert(0, placeholder)
        e.config(foreground=TXT3)
        def on_focus_in(ev):
            if e.get() == placeholder:
                e.delete(0, "end")
                e.config(foreground=TXT)
        def on_focus_out(ev):
            if not e.get():
                e.insert(0, placeholder)
                e.config(foreground=TXT3)
        e.bind("<FocusIn>", on_focus_in)
        e.bind("<FocusOut>", on_focus_out)
    return e


def stat_card(parent, icon, title, value, color=PRI, sub=None):
    f = Card(parent, padx=20, pady=16)
    # Renkli üst çizgi
    bar = tk.Frame(f, bg=color, height=3)
    bar.pack(fill="x")
    # İç içerik
    inner = tk.Frame(f, bg=CARD)
    inner.pack(fill="both", expand=True, pady=(12, 0))
    # İkon + başlık
    top = tk.Frame(inner, bg=CARD)
    top.pack(fill="x")
    tk.Label(top, text=icon, bg=CARD, fg=color, font=(FN, 20)).pack(side="left", padx=(0, 10))
    tk.Label(top, text=title, bg=CARD, fg=TXT2, font=(FN, 10)).pack(side="left", anchor="s", pady=(0, 2))
    # Değer
    tk.Label(inner, text=str(value), bg=CARD, fg=TXT, font=(FN, 22, "bold")).pack(anchor="w", pady=(6, 0))
    if sub:
        tk.Label(inner, text=sub, bg=CARD, fg=TXT2, font=(FN, 9)).pack(anchor="w")
    return f


def make_table(parent, cols, heights=None):
    frame = tk.Frame(parent, bg=BG)
    frame.pack(fill="both", expand=True)
    tree = ttk.Treeview(frame, columns=cols, show="headings",
                        style="Treeview", selectmode="browse")
    vsb = ttk.Scrollbar(frame, orient="vertical", command=tree.yview, style="Vertical.TScrollbar")
    tree.configure(yscrollcommand=vsb.set)
    vsb.pack(side="right", fill="y")
    tree.pack(side="left", fill="both", expand=True)
    tree.tag_configure("even", background=TR2)
    tree.tag_configure("odd", background=TR1)
    tree.tag_configure("danger", background="#2D0F0F", foreground=ERR)
    tree.tag_configure("warn", background="#2D1F0A", foreground=WARN)
    tree.tag_configure("ok", background="#0F2D18", foreground=OK)
    return tree


def modal(parent, title, w=500, h=400):
    top = tk.Toplevel(parent)
    top.title(title)
    top.configure(bg=SURF)
    top.geometry(f"{w}x{h}")
    top.transient(parent)
    top.grab_set()
    set_icon(top)
    # Başlık
    tk.Frame(top, bg=PRI, height=3).pack(fill="x")
    tk.Label(top, text=title, bg=SURF, fg=TXT, font=(FN, 13, "bold"),
             pady=14, padx=20).pack(anchor="w")
    tk.Frame(top, bg=BOR, height=1).pack(fill="x")
    return top


def form_row(parent, label, widget_factory, row, required=False):
    bg = parent.cget("bg")
    txt = label + (" *" if required else "")
    tk.Label(parent, text=txt, bg=bg, fg=TXT2, font=(FN, 9),
             anchor="w", width=16).grid(row=row, column=0, sticky="w", padx=(16, 8), pady=5)
    w = widget_factory()
    w.grid(row=row, column=1, sticky="ew", padx=(0, 16), pady=5)
    return w


# ─────────────────────────────────────────────────────────────────
# GİRİŞ EKRANI
# ─────────────────────────────────────────────────────────────────
class LoginWindow:
    def __init__(self, root, db, on_success):
        self.root = root
        self.db = db
        self.on_success = on_success
        self._build()

    def _build(self):
        root = self.root
        root.configure(bg=BG)
        root.geometry("420x560")
        root.resizable(False, False)
        root.title("Site Yönetim Sistemi — Giriş")
        set_icon(root)

        outer = tk.Frame(root, bg=BG)
        outer.place(relx=0.5, rely=0.5, anchor="center")

        # Logo/ikon alanı
        canvas = tk.Canvas(outer, width=80, height=80, bg=BG, highlightthickness=0)
        canvas.pack(pady=(0, 10))
        canvas.create_oval(5, 5, 75, 75, fill="#1A2744", outline=BOR2, width=2)
        canvas.create_text(40, 38, text="⌂", fill=PRI, font=(FN, 32))

        tk.Label(outer, text="Site Yönetim Sistemi", bg=BG, fg=TXT,
                 font=(FN, 18, "bold")).pack(pady=(0, 4))
        tk.Label(outer, text="Hesabınıza giriş yapın", bg=BG, fg=TXT2,
                 font=(FN, 11)).pack(pady=(0, 30))

        box = Card(outer, padx=30, pady=30)
        box.pack(fill="x", ipadx=10)
        tk.Frame(box, bg=PRI, height=3).pack(fill="x", pady=(0, 20))

        # Kullanıcı adı
        tk.Label(box, text="Kullanıcı Adı", bg=CARD, fg=TXT2, font=(FN, 9)).pack(anchor="w")
        self.uname_var = tk.StringVar()
        eu = ttk.Entry(box, textvariable=self.uname_var, font=(FN, 12), width=26)
        eu.pack(fill="x", ipady=6, pady=(4, 14))

        # Şifre
        tk.Label(box, text="Şifre", bg=CARD, fg=TXT2, font=(FN, 9)).pack(anchor="w")
        self.pw_var = tk.StringVar()
        ep = ttk.Entry(box, textvariable=self.pw_var, show="●", font=(FN, 12), width=26)
        ep.pack(fill="x", ipady=6, pady=(4, 20))

        self.err_lbl = tk.Label(box, text="", bg=CARD, fg=ERR, font=(FN, 9))
        self.err_lbl.pack()

        btn = tk.Button(box, text="  Giriş Yap  →", bg=PRI, fg="white",
                        font=(FN, 11, "bold"), relief="flat", cursor="hand2",
                        activebackground=PRI2, activeforeground="white",
                        command=self._login, pady=10)
        btn.pack(fill="x", pady=(10, 0))

        tk.Label(outer, text="Varsayılan: admin / admin123", bg=BG, fg=TXT3,
                 font=(FN, 9)).pack(pady=(14, 0))

        eu.focus_set()
        root.bind("<Return>", lambda e: self._login())

    def _login(self):
        u = self.uname_var.get().strip()
        p = self.pw_var.get().strip()
        if not u or not p:
            self.err_lbl.config(text="Kullanıcı adı ve şifre giriniz.")
            return
        user = self.db.login(u, p)
        if user:
            self.on_success(user)
        else:
            self.err_lbl.config(text="❌  Geçersiz kullanıcı adı veya şifre.")


# ─────────────────────────────────────────────────────────────────
# ANA UYGULAMA
# ─────────────────────────────────────────────────────────────────
class App:
    NAV = [
        ("dashboard",    "⊞",  "Dashboard",        False),
        ("daireler",     "⌂",  "Daireler",          False),
        ("sakinler",     "⚇",  "Sakinler",          False),
        ("aidat",        "◈",  "Aidat Tanımları",   True),
        ("odemeler",     "⊕",  "Ödemeler",          False),
        ("gecikmeler",   "⊘",  "Gecikmeler",        False),
        ("harcamalar",   "≡",  "Harcamalar",        True),
        ("raporlar",     "◎",  "Raporlar",          False),
        ("duyurular",    "⊛",  "Duyurular",         False),
        ("kullanicilar", "⊙",  "Kullanıcılar",      True),
    ]

    def __init__(self, root, db, user):
        self.root = root
        self.db = db
        self.user = user
        self.is_admin = user["rol"] == "admin"
        self.current_view = None
        self.nav_btns = {}
        self._build()
        self.navigate("dashboard")

    def _build(self):
        self.root.configure(bg=BG)
        self.root.geometry("1260x780")
        self.root.minsize(1100, 650)
        self.root.title("Site Yönetim Sistemi")
        set_icon(self.root)

        # Ana çerçeve
        main = tk.Frame(self.root, bg=BG)
        main.pack(fill="both", expand=True)

        # ── Sidebar ───────────────────────────────
        self.sb = tk.Frame(main, bg=SB, width=220)
        self.sb.pack(side="left", fill="y")
        self.sb.pack_propagate(False)

        # Logo
        logo_f = tk.Frame(self.sb, bg=SB, pady=20)
        logo_f.pack(fill="x")
        canvas = tk.Canvas(logo_f, width=42, height=42, bg=SB, highlightthickness=0)
        canvas.pack(side="left", padx=(16, 8))
        canvas.create_oval(3, 3, 39, 39, fill="#1A2744", outline=BOR2)
        canvas.create_text(21, 21, text="⌂", fill=PRI, font=(FN, 18))
        title_f = tk.Frame(logo_f, bg=SB)
        title_f.pack(side="left")
        tk.Label(title_f, text="SİTE YÖNETİM", bg=SB, fg=TXT, font=(FN, 10, "bold")).pack(anchor="w")
        tk.Label(title_f, text="SİSTEMİ", bg=SB, fg=PRI, font=(FN, 8)).pack(anchor="w")

        tk.Frame(self.sb, bg=BOR, height=1).pack(fill="x", padx=12, pady=(0, 8))

        # Nav butonları
        for key, icon, label, admin_only in self.NAV:
            if admin_only and not self.is_admin:
                continue
            btn = tk.Button(self.sb, text=f"  {icon}   {label}", anchor="w",
                            bg=SB, fg=TXT2, font=(FN, 10), relief="flat",
                            activebackground=SBSEL, activeforeground=TXT,
                            cursor="hand2", pady=10, padx=8,
                            command=lambda k=key: self.navigate(k))
            btn.pack(fill="x", padx=8, pady=1)
            btn.bind("<Enter>", lambda e, b=btn, k=key: self._nav_hover(b, k, True))
            btn.bind("<Leave>", lambda e, b=btn, k=key: self._nav_hover(b, k, False))
            self.nav_btns[key] = btn

        # Kullanıcı bilgisi (alt)
        tk.Frame(self.sb, bg=BOR, height=1).pack(fill="x", padx=12, pady=8, side="bottom")
        user_f = tk.Frame(self.sb, bg=SB, pady=12)
        user_f.pack(side="bottom", fill="x", padx=12)
        role_txt = "Yönetici" if self.is_admin else "Sakin"
        role_col = PRI if self.is_admin else OK
        tk.Label(user_f, text=self.user["ad_soyad"], bg=SB, fg=TXT,
                 font=(FN, 10, "bold")).pack(anchor="w")
        tk.Label(user_f, text=role_txt, bg=SB, fg=role_col, font=(FN, 9)).pack(anchor="w")
        tk.Button(user_f, text="Çıkış Yap", bg=SB, fg=ERR, font=(FN, 9),
                  relief="flat", cursor="hand2",
                  command=self._logout).pack(anchor="w", pady=(6, 0))

        # ── İçerik Alanı ─────────────────────────
        self.content = tk.Frame(main, bg=BG)
        self.content.pack(side="left", fill="both", expand=True)

        # Üst bar
        self.topbar = tk.Frame(self.content, bg=SURF, height=52)
        self.topbar.pack(fill="x")
        self.topbar.pack_propagate(False)
        tk.Frame(self.topbar, bg=BOR, height=1).pack(side="bottom", fill="x")
        self.page_title = tk.Label(self.topbar, text="", bg=SURF, fg=TXT,
                                   font=(FN, 13, "bold"), padx=24)
        self.page_title.pack(side="left", fill="y")
        today_str = datetime.now().strftime("%d %B %Y, %A")
        tk.Label(self.topbar, text=today_str, bg=SURF, fg=TXT2,
                 font=(FN, 9), padx=20).pack(side="right", fill="y")

        # Sayfa frame
        self.page_frame = tk.Frame(self.content, bg=BG)
        self.page_frame.pack(fill="both", expand=True)

    def _nav_hover(self, btn, key, enter):
        if self.current_view == key:
            return
        btn.config(bg=SBHOV if enter else SB, fg=TXT if enter else TXT2)

    def navigate(self, key):
        if self.current_view == key:
            return
        # Eski sayfayı temizle
        for w in self.page_frame.winfo_children():
            w.destroy()
        # Nav buton stillerini güncelle
        if self.current_view and self.current_view in self.nav_btns:
            self.nav_btns[self.current_view].config(bg=SB, fg=TXT2)
        if key in self.nav_btns:
            self.nav_btns[key].config(bg=SBSEL, fg=TXT)
        self.current_view = key
        # Başlık
        for k, icon, label, _ in self.NAV:
            if k == key:
                self.page_title.config(text=f"{icon}  {label}")
                break
        # Görünümü yükle
        views = {
            "dashboard":    DashboardView,
            "daireler":     DairelerView,
            "sakinler":     SakinlerView,
            "aidat":        AidatView,
            "odemeler":     OdemelerView,
            "gecikmeler":   GecikmelerView,
            "harcamalar":   HarcamalarView,
            "raporlar":     RaporlarView,
            "duyurular":    DuyurularView,
            "kullanicilar": KullanicilarView,
        }
        if key in views:
            views[key](self.page_frame, self.db, self.user)

    def _logout(self):
        if messagebox.askyesno("Çıkış", "Oturumu kapatmak istiyor musunuz?"):
            self.root.destroy()

# ─────────────────────────────────────────────────────────────────
# DASHBOARD
# ─────────────────────────────────────────────────────────────────
class DashboardView:
    def __init__(self, parent, db, user):
        self.parent = parent
        self.db = db
        self.user = user
        self._build()

    def _build(self):
        p = self.parent
        scroll_canvas = tk.Canvas(p, bg=BG, highlightthickness=0)
        vsb = ttk.Scrollbar(p, orient="vertical", command=scroll_canvas.yview)
        scroll_canvas.configure(yscrollcommand=vsb.set)
        vsb.pack(side="right", fill="y")
        scroll_canvas.pack(side="left", fill="both", expand=True)
        inner = tk.Frame(scroll_canvas, bg=BG)
        win_id = scroll_canvas.create_window((0, 0), window=inner, anchor="nw")
        inner.bind("<Configure>", lambda e: scroll_canvas.configure(
            scrollregion=scroll_canvas.bbox("all")))
        scroll_canvas.bind("<Configure>", lambda e: scroll_canvas.itemconfig(win_id, width=e.width))
        #scroll_canvas.bind_all("", lambda e: scroll_canvas.yview_scroll(-1 if e.delta > 0 else 1, "units"))
        scroll_canvas.bind_all("<MouseWheel>", lambda e: scroll_canvas.yview_scroll(-1 if e.delta > 0 else 1, "units") if scroll_canvas.winfo_exists() else None)

        data = self.db.get_dashboard()
        pad = dict(padx=20, pady=20)

        # Üst başlık
        header = tk.Frame(inner, bg=BG)
        header.pack(fill="x", **pad)
        tk.Label(header, text="Dashboard", bg=BG, fg=TXT, font=(FN, 20, "bold")).pack(side="left")
        tk.Button(header, text="↻  Yenile", bg=CARD, fg=TXT2, font=(FN, 9),
                  relief="flat", cursor="hand2", padx=10, pady=4,
                  command=self._refresh).pack(side="right")

        # ── İstatistik Kartları ────────────────────
        cards_f = tk.Frame(inner, bg=BG)
        cards_f.pack(fill="x", padx=20, pady=(0, 16))
        cards_data = [
            ("⌂", "Toplam Daire", data["toplam_daire"], PRI, None),
            ("⚇", "Aktif Sakin", data["toplam_sakin"], ACC, None),
            ("⊕", "Bu Ay Tahsilat", f"₺{data['bu_ay_tahsilat']:,.0f}", OK, "Aylık toplam"),
            ("≡", "Bu Ay Harcama", f"₺{data['bu_ay_harcama']:,.0f}", WARN, "Aylık toplam"),
            ("⊘", "Geciken Ödeme", data["toplam_gecikme"], ERR, "Daire sayısı"),
        ]
        for i, (icon, title, val, col, sub) in enumerate(cards_data):
            c = stat_card(cards_f, icon, title, val, col, sub)
            c.grid(row=0, column=i, sticky="nsew", padx=(0, 10) if i < 4 else 0)
            cards_f.columnconfigure(i, weight=1)

        # ── Orta Bölüm ────────────────────────────
        mid = tk.Frame(inner, bg=BG)
        mid.pack(fill="both", expand=True, padx=20, pady=(0, 16))
        mid.columnconfigure(0, weight=2)
        mid.columnconfigure(1, weight=1)

        # Aylık tahsilat grafiği (canvas çubuğu)
        chart_f = Card(mid, padx=16, pady=16)
        chart_f.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        tk.Label(chart_f, text="Son 6 Ay Tahsilat", bg=CARD, fg=TXT,
                 font=(FN, 11, "bold")).pack(anchor="w", pady=(0, 12))
        self._draw_bar_chart(chart_f, data["aylik_tahsilat"])

        # Harcama kategorileri
        kat_f = Card(mid, padx=16, pady=16)
        kat_f.grid(row=0, column=1, sticky="nsew")
        tk.Label(kat_f, text="Harcama Dağılımı", bg=CARD, fg=TXT,
                 font=(FN, 11, "bold")).pack(anchor="w", pady=(0, 12))
        toplam_h = sum(k["toplam"] for k in data["kat_dagilim"]) or 1
        for k in data["kat_dagilim"]:
            row_f = tk.Frame(kat_f, bg=CARD)
            row_f.pack(fill="x", pady=3)
            pct = k["toplam"] / toplam_h
            tk.Label(row_f, text=k["ad"], bg=CARD, fg=TXT, font=(FN, 9), width=14, anchor="w").pack(side="left")
            bar_bg = tk.Frame(row_f, bg=BOR, height=6)
            bar_bg.pack(side="left", fill="x", expand=True, padx=6)
            bar_bg.update_idletasks()
            bar_w = max(4, int(140 * pct))
            tk.Frame(bar_bg, bg=k.get("renk", PRI), height=6, width=bar_w).place(x=0, y=0)
            tk.Label(row_f, text=f"₺{k['toplam']:,.0f}", bg=CARD, fg=TXT2,
                     font=(FN, 8), width=10, anchor="e").pack(side="right")

        # ── Son Ödemeler ──────────────────────────
        bot = tk.Frame(inner, bg=BG)
        bot.pack(fill="x", padx=20, pady=(0, 24))
        son_f = Card(bot, padx=0, pady=0)
        son_f.pack(fill="x")
        hdr_f = tk.Frame(son_f, bg=CARD, padx=16, pady=12)
        hdr_f.pack(fill="x")
        tk.Label(hdr_f, text="Son Ödemeler", bg=CARD, fg=TXT,
                 font=(FN, 11, "bold")).pack(side="left")
        cols = ("Tarih", "Daire", "Dönem", "Tutar", "Yöntem")
        tree = ttk.Treeview(son_f, columns=cols, show="headings",
                            height=5, style="Treeview")
        widths = [110, 160, 100, 100, 100]
        for c, w in zip(cols, widths):
            tree.heading(c, text=c)
            tree.column(c, width=w, anchor="center")
        for i, o in enumerate(data["son_odemeler"]):
            tree.insert("", "end",
                        values=(o["odeme_tarihi"], o.get("daire_label",""),
                                o.get("aidat_donem",""), f"₺{o['tutar']:,.0f}",
                                o["odeme_yontemi"]),
                        tags=("even" if i % 2 else "odd",))
        tree.pack(fill="x", padx=0)

    def _draw_bar_chart(self, parent, data):
        cw, ch = 460, 140
        c = tk.Canvas(parent, bg=CARD, width=cw, height=ch, highlightthickness=0)
        c.pack(fill="x")
        if not data:
            return
        max_val = max(d["tutar"] for d in data) or 1
        bar_w = 48
        gap = (cw - len(data) * bar_w) // (len(data) + 1)
        for i, d in enumerate(data):
            x = gap + i * (bar_w + gap)
            bh = max(4, int((d["tutar"] / max_val) * 100))
            y1 = ch - 28 - bh
            y2 = ch - 28
            c.create_rectangle(x, y1, x + bar_w, y2, fill=PRI, outline="", width=0)
            c.create_text(x + bar_w // 2, ch - 12, text=d["ay"][5:],
                          fill=TXT2, font=(FN, 8))
            if d["tutar"] > 0:
                c.create_text(x + bar_w // 2, y1 - 8,
                              text=f"₺{d['tutar']:,.0f}", fill=TXT2, font=(FN, 7))

    def _refresh(self):
        for w in self.parent.winfo_children():
            w.destroy()
        DashboardView(self.parent, self.db, self.user)


# ─────────────────────────────────────────────────────────────────
# DAİRELER
# ─────────────────────────────────────────────────────────────────
class DairelerView:
    def __init__(self, parent, db, user):
        self.parent = parent
        self.db = db
        self.user = user
        self._build()

    def _build(self):
        p = self.parent
        top = tk.Frame(p, bg=BG, pady=16, padx=20)
        top.pack(fill="x")
        tk.Label(top, text="Daire Listesi", bg=BG, fg=TXT, font=(FN, 16, "bold")).pack(side="left")
        if self.user["rol"] == "admin":
            tk.Button(top, text="＋  Yeni Daire", bg=PRI, fg="white",
                      font=(FN, 10, "bold"), relief="flat", cursor="hand2",
                      padx=14, pady=6, command=self._add).pack(side="right")

        # Arama
        sf = tk.Frame(p, bg=BG, padx=20)
        sf.pack(fill="x", pady=(0, 12))
        self.search_var = tk.StringVar()
        self.search_var.trace("w", lambda *a: self._load())
        se = ttk.Entry(sf, textvariable=self.search_var, width=30)
        se.pack(side="left", ipady=5)
        tk.Label(sf, text="  🔍  Blok veya daire no ile ara...", bg=BG, fg=TXT3, font=(FN, 9)).pack(side="left")

        # Tablo
        cols = ("Blok", "Daire No", "Kat", "Tip", "m²", "Sakin", "İşlem")
        table_f = tk.Frame(p, bg=BG, padx=20)
        table_f.pack(fill="both", expand=True, pady=(0, 16))
        self.tree = make_table(table_f, cols)
        widths = [70, 80, 60, 80, 60, 200, 120]
        for c, w in zip(cols, widths):
            self.tree.heading(c, text=c, command=lambda col=c: None)
            self.tree.column(c, width=w, anchor="center" if c != "Sakin" else "w")
        self.tree.bind("<Double-1>", lambda e: self._edit())
        self._load()

        # Alt butonlar
        if self.user["rol"] == "admin":
            bf = tk.Frame(p, bg=BG, padx=20, pady=8)
            bf.pack(fill="x")
            tk.Button(bf, text="✏  Düzenle", bg=CARD2, fg=TXT, font=(FN, 10),
                      relief="flat", cursor="hand2", padx=12, pady=5,
                      command=self._edit).pack(side="left", padx=(0, 8))
            tk.Button(bf, text="🗑  Sil", bg=ERR, fg="white", font=(FN, 10),
                      relief="flat", cursor="hand2", padx=12, pady=5,
                      command=self._delete).pack(side="left")

    def _load(self):
        q = self.search_var.get().lower()
        for r in self.tree.get_children():
            self.tree.delete(r)
        for i, d in enumerate(self.db.get_daireler()):
            if q and q not in f"{d['blok']} {d['daire_no']}".lower():
                continue
            self.tree.insert("", "end", iid=d["id"],
                             values=(d["blok"], d["daire_no"], d["kat"],
                                     d["tip"], d["metrekare"],
                                     d.get("sakin_adi") or "—", ""),
                             tags=("even" if i % 2 else "odd",))

    def _get_sel(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("Uyarı", "Lütfen bir daire seçin.")
            return None
        return int(sel[0])

    def _add(self):
        self._form(None)

    def _edit(self):
        id = self._get_sel()
        if id:
            self._form(id)

    def _form(self, id=None):
        data = {}
        if id:
            rows = self.db.get_daireler()
            for r in rows:
                if r["id"] == id:
                    data = r
                    break
        title = "Daire Düzenle" if id else "Yeni Daire Ekle"
        top = modal(self.parent, title, 440, 400)
        body = tk.Frame(top, bg=SURF, padx=0, pady=0)
        body.pack(fill="both", expand=True)
        body.columnconfigure(1, weight=1)

        fields = {}
        rows_def = [
            ("Blok", "blok", ["A", "B", "C", "D"]),
            ("Daire No", "daire_no", None),
            ("Kat", "kat", None),
            ("Tip", "tip", ["1+0", "1+1", "2+1", "3+1", "4+1", "Dubleks"]),
            ("Metrekare", "metrekare", None),
            ("Açıklama", "aciklama", None),
        ]
        for ri, (lbl_txt, key, opts) in enumerate(rows_def):
            tk.Label(body, text=lbl_txt, bg=SURF, fg=TXT2, font=(FN, 9), anchor="w", width=14).grid(
                row=ri, column=0, sticky="w", padx=(20, 8), pady=7)
            var = tk.StringVar(value=str(data.get(key, "")))
            if opts:
                w = ttk.Combobox(body, textvariable=var, values=opts, state="readonly", width=22)
            else:
                w = ttk.Entry(body, textvariable=var, width=24)
            w.grid(row=ri, column=1, sticky="ew", padx=(0, 20), pady=7)
            fields[key] = var

        def save():
            d = {k: v.get() for k, v in fields.items()}
            if not d["daire_no"]:
                messagebox.showerror("Hata", "Daire no zorunludur.", parent=top)
                return
            try:
                d["kat"] = int(d["kat"]) if d["kat"] else 0
                d["metrekare"] = float(d["metrekare"]) if d["metrekare"] else 0
            except ValueError:
                messagebox.showerror("Hata", "Geçersiz sayısal değer.", parent=top)
                return
            if id:
                self.db.update_daire(id, d)
            else:
                self.db.add_daire(d)
            top.destroy()
            self._load()

        btn_f = tk.Frame(top, bg=SURF, pady=12)
        btn_f.pack(fill="x", padx=20)
        tk.Button(btn_f, text="Kaydet", bg=PRI, fg="white", font=(FN, 10, "bold"),
                  relief="flat", cursor="hand2", padx=14, pady=7, command=save).pack(side="right")
        tk.Button(btn_f, text="İptal", bg=CARD, fg=TXT2, font=(FN, 10),
                  relief="flat", cursor="hand2", padx=14, pady=7,
                  command=top.destroy).pack(side="right", padx=(0, 8))

    def _delete(self):
        id = self._get_sel()
        if id and messagebox.askyesno("Onay", "Bu daireyi silmek istiyor musunuz?"):
            self.db.delete_daire(id)
            self._load()


# ─────────────────────────────────────────────────────────────────
# SAKİNLER
# ─────────────────────────────────────────────────────────────────
class SakinlerView:
    def __init__(self, parent, db, user):
        self.parent = parent
        self.db = db
        self.user = user
        self._build()

    def _build(self):
        p = self.parent
        top = tk.Frame(p, bg=BG, pady=16, padx=20)
        top.pack(fill="x")
        tk.Label(top, text="Sakin Listesi", bg=BG, fg=TXT, font=(FN, 16, "bold")).pack(side="left")
        if self.user["rol"] == "admin":
            tk.Button(top, text="＋  Yeni Sakin", bg=PRI, fg="white",
                      font=(FN, 10, "bold"), relief="flat", cursor="hand2",
                      padx=14, pady=6, command=self._add).pack(side="right")

        # Filtre
        ff = tk.Frame(p, bg=BG, padx=20)
        ff.pack(fill="x", pady=(0, 12))
        self.search_var = tk.StringVar()
        self.search_var.trace("w", lambda *a: self._load())
        ttk.Entry(ff, textvariable=self.search_var, width=28).pack(side="left", ipady=5)
        tk.Label(ff, text="  🔍  Ad soyad veya telefon ara...", bg=BG, fg=TXT3, font=(FN, 9)).pack(side="left")
        self.aktif_var = tk.BooleanVar(value=True)
        tk.Checkbutton(ff, text="Sadece aktif sakinler", variable=self.aktif_var,
                       bg=BG, fg=TXT2, font=(FN, 9),
                       selectcolor=BOR, activebackground=BG,
                       command=self._load).pack(side="right")

        cols = ("Ad Soyad", "Daire", "Tipi", "Telefon", "E-posta", "Giriş Tarihi", "Durum")
        table_f = tk.Frame(p, bg=BG, padx=20)
        table_f.pack(fill="both", expand=True, pady=(0, 16))
        self.tree = make_table(table_f, cols)
        widths = [160, 140, 70, 110, 160, 100, 70]
        for c, w in zip(cols, widths):
            self.tree.heading(c, text=c)
            self.tree.column(c, width=w, anchor="w" if c in ("Ad Soyad", "E-posta", "Daire") else "center")
        self._load()

        if self.user["rol"] == "admin":
            bf = tk.Frame(p, bg=BG, padx=20, pady=8)
            bf.pack(fill="x")
            tk.Button(bf, text="✏  Düzenle", bg=CARD2, fg=TXT, font=(FN, 10),
                      relief="flat", cursor="hand2", padx=12, pady=5,
                      command=self._edit).pack(side="left", padx=(0, 8))
            tk.Button(bf, text="⏸  Pasif/Aktif", bg=WARN, fg="white", font=(FN, 10),
                      relief="flat", cursor="hand2", padx=12, pady=5,
                      command=self._toggle).pack(side="left")

    def _load(self):
        q = self.search_var.get().lower()
        aktif_only = self.aktif_var.get()
        for r in self.tree.get_children():
            self.tree.delete(r)
        for i, s in enumerate(self.db.get_sakinler()):
            if aktif_only and not s["aktif"]:
                continue
            full = f"{s['ad']} {s['soyad']}"
            if q and q not in full.lower() and q not in (s.get("telefon","") or ""):
                continue
            durum = "Aktif" if s["aktif"] else "Pasif"
            tag = ("even" if i % 2 else "odd") if s["aktif"] else "danger"
            self.tree.insert("", "end", iid=s["id"],
                             values=(full, s.get("daire_label","—"),
                                     s["tipi"].capitalize(), s.get("telefon",""),
                                     s.get("email",""), s.get("giris_tarihi",""),
                                     durum),
                             tags=(tag,))

    def _get_sel(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("Uyarı", "Bir sakin seçin.")
            return None
        return int(sel[0])

    def _add(self):
        self._form(None)

    def _edit(self):
        id = self._get_sel()
        if id:
            self._form(id)

    def _form(self, id=None):
        data = {}
        if id:
            for s in self.db.get_sakinler():
                if s["id"] == id:
                    data = s
                    break
        title = "Sakin Düzenle" if id else "Yeni Sakin Ekle"
        top = modal(self.parent, title, 500, 520)
        body = tk.Frame(top, bg=SURF)
        body.pack(fill="both", expand=True)
        body.columnconfigure(1, weight=1)

        daireler = self.db.get_daire_list()
        daire_map = {d["label"]: d["id"] for d in daireler}
        daire_labels = list(daire_map.keys())
        cur_daire = ""
        for d in daireler:
            if d["id"] == data.get("daire_id"):
                cur_daire = d["label"]
                break

        fields = {}
        rows_def = [
            ("Ad *", "ad", None), ("Soyad *", "soyad", None),
            ("TC Kimlik", "tc_kimlik", None), ("Telefon", "telefon", None),
            ("E-posta", "email", None), ("Giriş Tarihi", "giris_tarihi", None),
            ("Notlar", "notlar", None),
        ]
        for ri, (lbl_txt, key, opts) in enumerate(rows_def):
            tk.Label(body, text=lbl_txt, bg=SURF, fg=TXT2, font=(FN, 9), anchor="w", width=14).grid(
                row=ri+1, column=0, sticky="w", padx=(20, 8), pady=6)
            var = tk.StringVar(value=str(data.get(key, "")))
            w = ttk.Entry(body, textvariable=var, width=28)
            w.grid(row=ri+1, column=1, sticky="ew", padx=(0, 20), pady=6)
            fields[key] = var

        # Daire seçimi
        tk.Label(body, text="Daire", bg=SURF, fg=TXT2, font=(FN, 9), anchor="w", width=14).grid(
            row=0, column=0, sticky="w", padx=(20, 8), pady=6)
        daire_var = tk.StringVar(value=cur_daire)
        ttk.Combobox(body, textvariable=daire_var, values=daire_labels,
                     state="readonly", width=26).grid(row=0, column=1, sticky="ew", padx=(0, 20))

        # Tip
        ti = len(rows_def) + 1
        tk.Label(body, text="Tipi", bg=SURF, fg=TXT2, font=(FN, 9), anchor="w", width=14).grid(
            row=ti, column=0, sticky="w", padx=(20, 8), pady=6)
        tip_var = tk.StringVar(value=data.get("tipi", "malik"))
        ttk.Combobox(body, textvariable=tip_var, values=["malik", "kiracı"],
                     state="readonly", width=26).grid(row=ti, column=1, sticky="ew", padx=(0, 20))

        def save():
            d = {k: v.get() for k, v in fields.items()}
            if not d["ad"] or not d["soyad"]:
                messagebox.showerror("Hata", "Ad ve soyad zorunludur.", parent=top)
                return
            d["tipi"] = tip_var.get()
            d["daire_id"] = daire_map.get(daire_var.get())
            if id:
                self.db.update_sakin(id, d)
            else:
                self.db.add_sakin(d)
            top.destroy()
            self._load()

        btn_f = tk.Frame(top, bg=SURF, pady=12)
        btn_f.pack(fill="x", padx=20)
        tk.Button(btn_f, text="Kaydet", bg=PRI, fg="white", font=(FN, 10, "bold"),
                  relief="flat", cursor="hand2", padx=14, pady=7, command=save).pack(side="right")
        tk.Button(btn_f, text="İptal", bg=CARD, fg=TXT2, font=(FN, 10),
                  relief="flat", cursor="hand2", padx=14, pady=7,
                  command=top.destroy).pack(side="right", padx=(0, 8))

    def _toggle(self):
        id = self._get_sel()
        if not id:
            return
        for s in self.db.get_sakinler():
            if s["id"] == id:
                self.db.toggle_sakin(id, 0 if s["aktif"] else 1)
                self._load()
                return


# ─────────────────────────────────────────────────────────────────
# AİDAT TANIMLARI
# ─────────────────────────────────────────────────────────────────
class AidatView:
    MONTHS = ["Ocak","Şubat","Mart","Nisan","Mayıs","Haziran",
              "Temmuz","Ağustos","Eylül","Ekim","Kasım","Aralık"]

    def __init__(self, parent, db, user):
        self.parent = parent
        self.db = db
        self.user = user
        self._build()

    def _build(self):
        p = self.parent
        top = tk.Frame(p, bg=BG, pady=16, padx=20)
        top.pack(fill="x")
        tk.Label(top, text="Aidat Tanımları", bg=BG, fg=TXT, font=(FN, 16, "bold")).pack(side="left")
        tk.Button(top, text="＋  Yeni Aidat Tanımı", bg=PRI, fg="white",
                  font=(FN, 10, "bold"), relief="flat", cursor="hand2",
                  padx=14, pady=6, command=self._add).pack(side="right")

        # Bilgi kartı
        info = Card(p, padx=16, pady=12)
        info.pack(fill="x", padx=20, pady=(0, 12))
        tk.Label(info, text="ℹ  Aidat tanımları tüm daireler için geçerlidir. "
                 "Her daire için ödeme takibi 'Ödemeler' bölümünden yapılır.",
                 bg=CARD, fg=TXT2, font=(FN, 9), wraplength=900, justify="left").pack(anchor="w")

        cols = ("Yıl", "Ay", "Tutar", "Son Ödeme Günü", "Açıklama", "Oluşturma")
        table_f = tk.Frame(p, bg=BG, padx=20)
        table_f.pack(fill="both", expand=True, pady=(0, 16))
        self.tree = make_table(table_f, cols)
        widths = [80, 100, 100, 130, 280, 130]
        for c, w in zip(cols, widths):
            self.tree.heading(c, text=c)
            self.tree.column(c, width=w, anchor="center" if c != "Açıklama" else "w")
        self._load()

        bf = tk.Frame(p, bg=BG, padx=20, pady=8)
        bf.pack(fill="x")
        tk.Button(bf, text="🗑  Tanımı Sil", bg=ERR, fg="white", font=(FN, 10),
                  relief="flat", cursor="hand2", padx=12, pady=5,
                  command=self._delete).pack(side="left")

    def _load(self):
        for r in self.tree.get_children():
            self.tree.delete(r)
        for i, a in enumerate(self.db.get_aidat_tanimlari()):
            ay_txt = self.MONTHS[a["ay"] - 1]
            self.tree.insert("", "end", iid=a["id"],
                             values=(a["yil"], ay_txt, f"₺{a['tutar']:,.0f}",
                                     f"{a['son_odeme_gunu']}. gün",
                                     a.get("aciklama",""),
                                     a.get("olusturma","")[:10]),
                             tags=("even" if i % 2 else "odd",))

    def _add(self):
        today = date.today()
        top = modal(self.parent, "Yeni Aidat Tanımı", 440, 360)
        body = tk.Frame(top, bg=SURF)
        body.pack(fill="both", expand=True, padx=20, pady=10)
        body.columnconfigure(1, weight=1)

        yil_var = tk.StringVar(value=str(today.year))
        ay_var = tk.StringVar(value=self.MONTHS[today.month - 1])
        tutar_var = tk.StringVar()
        gun_var = tk.StringVar(value="10")
        aciklama_var = tk.StringVar()

        for ri, (lbl_txt, var, opts) in enumerate([
            ("Yıl *", yil_var, [str(y) for y in range(today.year - 2, today.year + 3)]),
            ("Ay *", ay_var, self.MONTHS),
            ("Tutar (₺) *", tutar_var, None),
            ("Son Ödeme Günü", gun_var, None),
            ("Açıklama", aciklama_var, None),
        ]):
            tk.Label(body, text=lbl_txt, bg=SURF, fg=TXT2, font=(FN, 9), anchor="w", width=18).grid(
                row=ri, column=0, sticky="w", pady=8)
            if opts:
                w = ttk.Combobox(body, textvariable=var, values=opts, state="readonly", width=22)
            else:
                w = ttk.Entry(body, textvariable=var, width=24)
            w.grid(row=ri, column=1, sticky="ew", pady=8)

        def save():
            if not tutar_var.get():
                messagebox.showerror("Hata", "Tutar zorunludur.", parent=top)
                return
            try:
                ay_num = self.MONTHS.index(ay_var.get()) + 1
                d = {"yil": int(yil_var.get()), "ay": ay_num,
                     "tutar": float(tutar_var.get()), "son_odeme_gunu": int(gun_var.get() or 10),
                     "aciklama": aciklama_var.get()}
            except (ValueError, IndexError):
                messagebox.showerror("Hata", "Geçersiz değer.", parent=top)
                return
            self.db.add_aidat_tanim(d)
            top.destroy()
            self._load()

        btn_f = tk.Frame(top, bg=SURF, pady=10)
        btn_f.pack(fill="x", padx=20)
        tk.Button(btn_f, text="Kaydet", bg=PRI, fg="white", font=(FN, 10, "bold"),
                  relief="flat", padx=14, pady=7, command=save, cursor="hand2").pack(side="right")
        tk.Button(btn_f, text="İptal", bg=CARD, fg=TXT2, font=(FN, 10),
                  relief="flat", padx=14, pady=7, command=top.destroy, cursor="hand2").pack(side="right", padx=(0, 8))

    def _delete(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("Uyarı", "Bir tanım seçin.")
            return
        if messagebox.askyesno("Onay", "Bu aidat tanımını silmek istiyor musunuz?\nİlgili ödeme kayıtları da silinecek."):
            self.db.delete_aidat_tanim(int(sel[0]))
            self._load()


# ─────────────────────────────────────────────────────────────────
# ÖDEMELER
# ─────────────────────────────────────────────────────────────────
class OdemelerView:
    MONTHS = ["Ocak","Şubat","Mart","Nisan","Mayıs","Haziran",
              "Temmuz","Ağustos","Eylül","Ekim","Kasım","Aralık"]

    def __init__(self, parent, db, user):
        self.parent = parent
        self.db = db
        self.user = user
        self._build()

    def _build(self):
        p = self.parent
        top = tk.Frame(p, bg=BG, pady=16, padx=20)
        top.pack(fill="x")
        tk.Label(top, text="Ödeme Kayıtları", bg=BG, fg=TXT, font=(FN, 16, "bold")).pack(side="left")
        if self.user["rol"] == "admin":
            tk.Button(top, text="＋  Ödeme Kaydet", bg=OK, fg="white",
                      font=(FN, 10, "bold"), relief="flat", cursor="hand2",
                      padx=14, pady=6, command=self._add).pack(side="right")

        cols = ("Tarih", "Daire", "Dönem", "Tutar", "Yöntem", "Makbuz No", "Notlar")
        table_f = tk.Frame(p, bg=BG, padx=20)
        table_f.pack(fill="both", expand=True, pady=(8, 16))
        self.tree = make_table(table_f, cols)
        widths = [100, 160, 90, 90, 100, 110, 200]
        for c, w in zip(cols, widths):
            self.tree.heading(c, text=c)
            self.tree.column(c, width=w, anchor="center" if c not in ("Daire", "Notlar") else "w")
        self._load()

        if self.user["rol"] == "admin":
            bf = tk.Frame(p, bg=BG, padx=20, pady=8)
            bf.pack(fill="x")
            tk.Button(bf, text="🗑  Ödeme Sil", bg=ERR, fg="white", font=(FN, 10),
                      relief="flat", cursor="hand2", padx=12, pady=5,
                      command=self._delete).pack(side="left")
            # Özet
            self.sum_lbl = tk.Label(bf, text="", bg=BG, fg=TXT2, font=(FN, 10))
            self.sum_lbl.pack(side="right")
            self._update_summary()

    def _load(self):
        for r in self.tree.get_children():
            self.tree.delete(r)
        for i, o in enumerate(self.db.get_odemeler()):
            self.tree.insert("", "end", iid=o["id"],
                             values=(o["odeme_tarihi"], o.get("daire_label",""),
                                     o.get("aidat_donem",""), f"₺{o['tutar']:,.0f}",
                                     o["odeme_yontemi"], o.get("makbuz_no",""),
                                     o.get("notlar","")),
                             tags=("even" if i % 2 else "odd",))

    def _update_summary(self):
        odemeler = self.db.get_odemeler()
        total = sum(o["tutar"] for o in odemeler)
        if hasattr(self, "sum_lbl"):
            self.sum_lbl.config(text=f"Toplam Tahsilat: ₺{total:,.0f}  |  Kayıt: {len(odemeler)}")

    def _add(self):
        daireler = self.db.get_daire_list()
        tanimlar = self.db.get_aidat_tanimlari()
        if not daireler:
            messagebox.showwarning("Uyarı", "Önce daire ekleyin.")
            return
        if not tanimlar:
            messagebox.showwarning("Uyarı", "Önce aidat tanımı ekleyin.")
            return

        top = modal(self.parent, "Ödeme Kaydet", 460, 440)
        body = tk.Frame(top, bg=SURF)
        body.pack(fill="both", expand=True, padx=20, pady=10)
        body.columnconfigure(1, weight=1)

        daire_map = {d["label"]: d["id"] for d in daireler}
        tanim_labels = [f"{t['yil']}-{t['ay']:02d}  ₺{t['tutar']:,.0f}" for t in tanimlar]
        tanim_map = {lbl: t["id"] for lbl, t in zip(tanim_labels, tanimlar)}
        tutar_map = {t["id"]: t["tutar"] for t in tanimlar}

        daire_var = tk.StringVar()
        tanim_var = tk.StringVar()
        tutar_var = tk.StringVar()
        tarih_var = tk.StringVar(value=str(date.today()))
        yontem_var = tk.StringVar(value="Nakit")
        makbuz_var = tk.StringVar()
        notlar_var = tk.StringVar()

        def on_tanim_sel(*a):
            tid = tanim_map.get(tanim_var.get())
            if tid:
                tutar_var.set(str(tutar_map[tid]))

        tanim_var.trace("w", on_tanim_sel)

        for ri, (lbl_txt, var, opts, w_type) in enumerate([
            ("Daire *", daire_var, list(daire_map.keys()), "combo"),
            ("Aidat Dönemi *", tanim_var, tanim_labels, "combo"),
            ("Tutar (₺) *", tutar_var, None, "entry"),
            ("Ödeme Tarihi *", tarih_var, None, "entry"),
            ("Ödeme Yöntemi", yontem_var, ["Nakit","Banka","EFT","Havale","Kredi Kartı"], "combo"),
            ("Makbuz No", makbuz_var, None, "entry"),
            ("Notlar", notlar_var, None, "entry"),
        ]):
            tk.Label(body, text=lbl_txt, bg=SURF, fg=TXT2, font=(FN, 9), anchor="w", width=16).grid(
                row=ri, column=0, sticky="w", pady=7)
            if w_type == "combo":
                w = ttk.Combobox(body, textvariable=var, values=opts, state="readonly", width=24)
            else:
                w = ttk.Entry(body, textvariable=var, width=26)
            w.grid(row=ri, column=1, sticky="ew", pady=7)

        def save():
            if not daire_var.get() or not tanim_var.get() or not tutar_var.get():
                messagebox.showerror("Hata", "Zorunlu alanları doldurun.", parent=top)
                return
            daire_id = daire_map[daire_var.get()]
            aidat_id = tanim_map[tanim_var.get()]
            if self.db.odeme_var_mi(daire_id, aidat_id):
                if not messagebox.askyesno("Uyarı",
                    "Bu daire için seçilen dönemde ödeme zaten var. Yine de kaydet?", parent=top):
                    return
            try:
                tutar = float(tutar_var.get())
            except ValueError:
                messagebox.showerror("Hata", "Geçersiz tutar.", parent=top)
                return
            self.db.add_odeme({
                "daire_id": daire_id, "aidat_id": aidat_id,
                "tutar": tutar, "odeme_tarihi": tarih_var.get(),
                "odeme_yontemi": yontem_var.get(), "makbuz_no": makbuz_var.get(),
                "notlar": notlar_var.get(), "kullanici_id": self.user["id"]
            })
            top.destroy()
            self._load()
            self._update_summary()

        btn_f = tk.Frame(top, bg=SURF, pady=10)
        btn_f.pack(fill="x", padx=20)
        tk.Button(btn_f, text="Kaydet", bg=OK, fg="white", font=(FN, 10, "bold"),
                  relief="flat", padx=14, pady=7, command=save, cursor="hand2").pack(side="right")
        tk.Button(btn_f, text="İptal", bg=CARD, fg=TXT2, font=(FN, 10),
                  relief="flat", padx=14, pady=7, command=top.destroy, cursor="hand2").pack(side="right", padx=(0, 8))

    def _delete(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("Uyarı", "Bir ödeme seçin.")
            return
        if messagebox.askyesno("Onay", "Bu ödeme kaydını silmek istiyor musunuz?"):
            self.db.delete_odeme(int(sel[0]))
            self._load()
            self._update_summary()


# ─────────────────────────────────────────────────────────────────
# GECİKMELER
# ─────────────────────────────────────────────────────────────────
class GecikmelerView:
    def __init__(self, parent, db, user):
        self.parent = parent
        self.db = db
        self.user = user
        self._build()

    def _build(self):
        p = self.parent
        top = tk.Frame(p, bg=BG, pady=16, padx=20)
        top.pack(fill="x")
        tk.Label(top, text="Geciken Ödemeler", bg=BG, fg=TXT, font=(FN, 16, "bold")).pack(side="left")
        tk.Button(top, text="↻  Yenile", bg=CARD2, fg=TXT2, font=(FN, 9),
                  relief="flat", cursor="hand2", padx=10, pady=4,
                  command=self._load_all).pack(side="right")

        # Özet kartları
        sf = tk.Frame(p, bg=BG, padx=20)
        sf.pack(fill="x", pady=(0, 12))
        self.toplam_lbl = tk.Label(sf, text="", bg=BG, fg=ERR, font=(FN, 12, "bold"))
        self.toplam_lbl.pack(side="left")
        self.tutar_lbl = tk.Label(sf, text="", bg=BG, fg=WARN, font=(FN, 12), padx=20)
        self.tutar_lbl.pack(side="left")

        cols = ("Daire", "Sakin", "Dönem", "Tutar", "Son Ödeme", "Gecikme (Gün)", "Durum")
        table_f = tk.Frame(p, bg=BG, padx=20)
        table_f.pack(fill="both", expand=True, pady=(0, 16))
        self.tree = make_table(table_f, cols)
        widths = [150, 160, 80, 90, 100, 110, 80]
        for c, w in zip(cols, widths):
            self.tree.heading(c, text=c)
            self.tree.column(c, width=w, anchor="center" if c not in ("Daire","Sakin") else "w")
        self._load_all()

        if self.user["rol"] == "admin":
            bf = tk.Frame(p, bg=BG, padx=20, pady=8)
            bf.pack(fill="x")
            tk.Button(bf, text="⊕  Ödeme Al", bg=OK, fg="white", font=(FN, 10, "bold"),
                      relief="flat", cursor="hand2", padx=14, pady=5,
                      command=self._quick_pay).pack(side="left")

    def _load_all(self):
        for r in self.tree.get_children():
            self.tree.delete(r)
        self._data = self.db.get_gecikmeler()
        toplam_tutar = sum(d["tutar"] for d in self._data)
        self.toplam_lbl.config(text=f"⚠  {len(self._data)} gecikmiş ödeme")
        self.tutar_lbl.config(text=f"Toplam: ₺{toplam_tutar:,.0f}")

        for i, d in enumerate(self._data):
            g = d["gecikme_gun"]
            if g > 60:
                tag = "danger"
                durum = "🔴 Kritik"
            elif g > 30:
                tag = "warn"
                durum = "🟡 Uyarı"
            else:
                tag = "odd"
                durum = "🔵 Normal"
            self.tree.insert("", "end", iid=i,
                             values=(d["daire"], d["sakin"], d["donem"],
                                     f"₺{d['tutar']:,.0f}", d["son_gun"],
                                     f"{g} gün", durum),
                             tags=(tag,))

    def _quick_pay(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("Uyarı", "Gecikmiş bir ödeme seçin.")
            return
        idx = int(sel[0])
        gecikme = self._data[idx]
        if messagebox.askyesno("Hızlı Ödeme",
            f"Daire: {gecikme['daire']}\nDönem: {gecikme['donem']}\n"
            f"Tutar: ₺{gecikme['tutar']:,.0f}\n\nÖdeme kaydedilsin mi?"):
            self.db.add_odeme({
                "daire_id": gecikme["daire_id"], "aidat_id": gecikme["aidat_id"],
                "tutar": gecikme["tutar"], "odeme_tarihi": str(date.today()),
                "odeme_yontemi": "Nakit", "kullanici_id": self.user["id"]
            })
            self._load_all()


# ─────────────────────────────────────────────────────────────────
# HARCAMALAR
# ─────────────────────────────────────────────────────────────────
class HarcamalarView:
    def __init__(self, parent, db, user):
        self.parent = parent
        self.db = db
        self.user = user
        self._build()

    def _build(self):
        p = self.parent
        top = tk.Frame(p, bg=BG, pady=16, padx=20)
        top.pack(fill="x")
        tk.Label(top, text="Harcama Kayıtları", bg=BG, fg=TXT, font=(FN, 16, "bold")).pack(side="left")
        tk.Button(top, text="＋  Yeni Harcama", bg=PRI, fg="white",
                  font=(FN, 10, "bold"), relief="flat", cursor="hand2",
                  padx=14, pady=6, command=self._add).pack(side="right")

        cols = ("Tarih", "Kategori", "Tutar", "Açıklama", "Belge No", "Kayıt")
        table_f = tk.Frame(p, bg=BG, padx=20)
        table_f.pack(fill="both", expand=True, pady=(8, 16))
        self.tree = make_table(table_f, cols)
        widths = [100, 130, 90, 280, 110, 110]
        for c, w in zip(cols, widths):
            self.tree.heading(c, text=c)
            self.tree.column(c, width=w, anchor="center" if c not in ("Açıklama",) else "w")
        self._load()

        bf = tk.Frame(p, bg=BG, padx=20, pady=8)
        bf.pack(fill="x")
        tk.Button(bf, text="🗑  Sil", bg=ERR, fg="white", font=(FN, 10),
                  relief="flat", cursor="hand2", padx=12, pady=5,
                  command=self._delete).pack(side="left")
        self.sum_lbl = tk.Label(bf, text="", bg=BG, fg=TXT2, font=(FN, 10))
        self.sum_lbl.pack(side="right")
        self._update_sum()

    def _load(self):
        for r in self.tree.get_children():
            self.tree.delete(r)
        for i, h in enumerate(self.db.get_harcamalar()):
            self.tree.insert("", "end", iid=h["id"],
                             values=(h["tarih"],
                                     f"{h.get('kat_ikon','')} {h.get('kat_ad','')}",
                                     f"₺{h['tutar']:,.0f}",
                                     h.get("aciklama",""), h.get("belge_no",""),
                                     h.get("olusturma","")[:10]),
                             tags=("even" if i % 2 else "odd",))

    def _update_sum(self):
        harcamalar = self.db.get_harcamalar()
        total = sum(h["tutar"] for h in harcamalar)
        self.sum_lbl.config(text=f"Toplam: ₺{total:,.0f}  |  Kayıt: {len(harcamalar)}")

    def _add(self):
        kategoriler = self.db.get_harcama_kategorileri()
        if not kategoriler:
            messagebox.showwarning("Uyarı", "Kategori bulunamadı.")
            return

        top = modal(self.parent, "Yeni Harcama", 440, 380)
        body = tk.Frame(top, bg=SURF)
        body.pack(fill="both", expand=True, padx=20, pady=10)
        body.columnconfigure(1, weight=1)

        kat_map = {f"{k['ikon']} {k['ad']}": k["id"] for k in kategoriler}
        kat_var = tk.StringVar()
        tutar_var = tk.StringVar()
        tarih_var = tk.StringVar(value=str(date.today()))
        aciklama_var = tk.StringVar()
        belge_var = tk.StringVar()

        for ri, (lbl_txt, var, opts, w_type) in enumerate([
            ("Kategori *", kat_var, list(kat_map.keys()), "combo"),
            ("Tutar (₺) *", tutar_var, None, "entry"),
            ("Tarih *", tarih_var, None, "entry"),
            ("Açıklama", aciklama_var, None, "entry"),
            ("Belge No", belge_var, None, "entry"),
        ]):
            tk.Label(body, text=lbl_txt, bg=SURF, fg=TXT2, font=(FN, 9), anchor="w", width=14).grid(
                row=ri, column=0, sticky="w", pady=8)
            if w_type == "combo":
                w = ttk.Combobox(body, textvariable=var, values=opts, state="readonly", width=24)
            else:
                w = ttk.Entry(body, textvariable=var, width=26)
            w.grid(row=ri, column=1, sticky="ew", pady=8)

        def save():
            if not kat_var.get() or not tutar_var.get():
                messagebox.showerror("Hata", "Zorunlu alanları doldurun.", parent=top)
                return
            try:
                tutar = float(tutar_var.get())
            except ValueError:
                messagebox.showerror("Hata", "Geçersiz tutar.", parent=top)
                return
            self.db.add_harcama({
                "kategori_id": kat_map[kat_var.get()], "tutar": tutar,
                "tarih": tarih_var.get(), "aciklama": aciklama_var.get(),
                "belge_no": belge_var.get(), "kullanici_id": self.user["id"]
            })
            top.destroy()
            self._load()
            self._update_sum()

        btn_f = tk.Frame(top, bg=SURF, pady=10)
        btn_f.pack(fill="x", padx=20)
        tk.Button(btn_f, text="Kaydet", bg=PRI, fg="white", font=(FN, 10, "bold"),
                  relief="flat", padx=14, pady=7, command=save, cursor="hand2").pack(side="right")
        tk.Button(btn_f, text="İptal", bg=CARD, fg=TXT2, font=(FN, 10),
                  relief="flat", padx=14, pady=7, command=top.destroy, cursor="hand2").pack(side="right", padx=(0, 8))

    def _delete(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("Uyarı", "Bir harcama seçin.")
            return
        if messagebox.askyesno("Onay", "Harcama kaydını silmek istiyor musunuz?"):
            self.db.delete_harcama(int(sel[0]))
            self._load()
            self._update_sum()


# ─────────────────────────────────────────────────────────────────
# RAPORLAR
# ─────────────────────────────────────────────────────────────────
class RaporlarView:
    MONTHS = ["Ocak","Şubat","Mart","Nisan","Mayıs","Haziran",
              "Temmuz","Ağustos","Eylül","Ekim","Kasım","Aralık"]

    def __init__(self, parent, db, user):
        self.parent = parent
        self.db = db
        self.user = user
        self._build()

    def _build(self):
        p = self.parent
        today = date.today()

        top = tk.Frame(p, bg=BG, pady=16, padx=20)
        top.pack(fill="x")
        tk.Label(top, text="Aylık Rapor", bg=BG, fg=TXT, font=(FN, 16, "bold")).pack(side="left")

        # Filtre
        ff = tk.Frame(top)
        ff.config(bg=BG)
        ff.pack(side="right")
        self.yil_var = tk.StringVar(value=str(today.year))
        self.ay_var = tk.StringVar(value=self.MONTHS[today.month - 1])
        ttk.Combobox(ff, textvariable=self.yil_var, values=[str(y) for y in range(today.year - 3, today.year + 2)],
                     state="readonly", width=8).pack(side="left", padx=4)
        ttk.Combobox(ff, textvariable=self.ay_var, values=self.MONTHS,
                     state="readonly", width=10).pack(side="left", padx=4)
        tk.Button(ff, text="Raporu Göster", bg=PRI, fg="white", font=(FN, 10, "bold"),
                  relief="flat", cursor="hand2", padx=12, pady=5,
                  command=self._show).pack(side="left", padx=4)

        self.report_frame = tk.Frame(p, bg=BG)
        self.report_frame.pack(fill="both", expand=True, padx=20, pady=12)
        self._show()

    def _show(self):
        for w in self.report_frame.winfo_children():
            w.destroy()
        try:
            yil = int(self.yil_var.get())
            ay = self.MONTHS.index(self.ay_var.get()) + 1
        except (ValueError, IndexError):
            return
        data = self.db.get_rapor(yil, ay)
        ay_lbl = f"{self.MONTHS[ay-1]} {yil}"
        rf = self.report_frame

        # Başlık
        tk.Label(rf, text=f"📋  {ay_lbl} Dönemi Raporu", bg=BG, fg=TXT,
                 font=(FN, 14, "bold")).pack(anchor="w", pady=(0, 16))

        # Stat kartları
        cards = tk.Frame(rf, bg=BG)
        cards.pack(fill="x", pady=(0, 20))
        stat_data = [
            ("⌂", "Toplam Daire", data["toplam_daire"], PRI),
            ("✓", "Ödeyen Daire", data["odenen_daire"], OK),
            ("✗", "Ödemeyem Daire", data["odenmeyen_daire"], ERR),
            ("⊕", "Tahsilat", f"₺{data['tahsilat']:,.0f}", OK),
            ("≡", "Harcama", f"₺{data['harcama']:,.0f}", WARN),
            ("◈", "Net Bakiye", f"₺{data['net']:,.0f}", PRI if data["net"] >= 0 else ERR),
        ]
        for i, (icon, title, val, col) in enumerate(stat_data):
            c = stat_card(cards, icon, title, val, col)
            c.grid(row=0, column=i, sticky="nsew", padx=(0, 8) if i < 5 else 0)
            cards.columnconfigure(i, weight=1)

        # Tahsilat oranı
        oran_f = Card(rf, padx=20, pady=14)
        oran_f.pack(fill="x", pady=(0, 16))
        tk.Label(oran_f, text="Tahsilat Oranı", bg=CARD, fg=TXT2, font=(FN, 10)).pack(anchor="w")
        oran = data["tahsilat_orani"]
        col = OK if oran >= 80 else WARN if oran >= 50 else ERR
        tk.Label(oran_f, text=f"%{oran:.1f}", bg=CARD, fg=col,
                 font=(FN, 28, "bold")).pack(anchor="w")
        bar_bg = tk.Frame(oran_f, bg=BOR, height=8)
        bar_bg.pack(fill="x", pady=(8, 0))
        bar_bg.update_idletasks()
        bar_w = int(bar_bg.winfo_width() * oran / 100) if bar_bg.winfo_width() > 10 else int(400 * oran / 100)
        tk.Frame(oran_f, bg=col, height=8, width=max(4, bar_w)).place(in_=bar_bg, x=0, y=0)

        # Harcama kategorileri
        if data["harcama_kategoriler"]:
            hk_f = Card(rf, padx=20, pady=14)
            hk_f.pack(fill="x")
            tk.Label(hk_f, text="Harcama Kategorileri", bg=CARD, fg=TXT,
                     font=(FN, 11, "bold")).pack(anchor="w", pady=(0, 10))
            for k in data["harcama_kategoriler"]:
                if k["t"] == 0:
                    continue
                row_f = tk.Frame(hk_f, bg=CARD)
                row_f.pack(fill="x", pady=2)
                tk.Label(row_f, text=f"{k['ikon']}  {k['ad']}", bg=CARD, fg=TXT,
                         font=(FN, 10), width=22, anchor="w").pack(side="left")
                tk.Label(row_f, text=f"₺{k['t']:,.0f}", bg=CARD, fg=WARN,
                         font=(FN, 10, "bold")).pack(side="right")


# ─────────────────────────────────────────────────────────────────
# DUYURULAR
# ─────────────────────────────────────────────────────────────────
class DuyurularView:
    def __init__(self, parent, db, user):
        self.parent = parent
        self.db = db
        self.user = user
        self._build()

    def _build(self):
        p = self.parent
        top = tk.Frame(p, bg=BG, pady=16, padx=20)
        top.pack(fill="x")
        tk.Label(top, text="Duyurular", bg=BG, fg=TXT, font=(FN, 16, "bold")).pack(side="left")
        if self.user["rol"] == "admin":
            tk.Button(top, text="＋  Yeni Duyuru", bg=PRI, fg="white",
                      font=(FN, 10, "bold"), relief="flat", cursor="hand2",
                      padx=14, pady=6, command=self._add).pack(side="right")

        # Sol: liste, Sağ: detay
        paned = tk.Frame(p, bg=BG)
        paned.pack(fill="both", expand=True, padx=20, pady=(0, 16))
        paned.columnconfigure(0, weight=1)
        paned.columnconfigure(1, weight=2)
        paned.rowconfigure(0, weight=1)

        list_f = Card(paned, padx=0, pady=0)
        list_f.grid(row=0, column=0, sticky="nsew", padx=(0, 10))

        detail_f = Card(paned, padx=20, pady=20)
        detail_f.grid(row=0, column=1, sticky="nsew")

        cols = ("Başlık", "Önem", "Tarih")
        self.tree = ttk.Treeview(list_f, columns=cols, show="headings",
                                  height=20, style="Treeview")
        vsb = ttk.Scrollbar(list_f, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=vsb.set)
        vsb.pack(side="right", fill="y")
        self.tree.pack(fill="both", expand=True)
        for c, w in zip(cols, [200, 70, 90]):
            self.tree.heading(c, text=c)
            self.tree.column(c, width=w, anchor="w" if c == "Başlık" else "center")
        self.tree.bind("<<TreeviewSelect>>", lambda e: self._show_detail(detail_f))
        self.tree.tag_configure("onemli", foreground=ERR)

        self.detail_f = detail_f
        self.detail_title = tk.Label(detail_f, text="", bg=CARD, fg=TXT,
                                      font=(FN, 13, "bold"), wraplength=400, justify="left")
        self.detail_title.pack(anchor="w", pady=(0, 6))
        self.detail_meta = tk.Label(detail_f, text="", bg=CARD, fg=TXT2, font=(FN, 9))
        self.detail_meta.pack(anchor="w", pady=(0, 12))
        sep(detail_f, CARD2)
        self.detail_body = tk.Text(detail_f, bg=CARD, fg=TXT, font=(FN, 10),
                                    relief="flat", wrap="word", height=14,
                                    insertbackground=TXT)
        self.detail_body.pack(fill="both", expand=True)

        if self.user["rol"] == "admin":
            bf = tk.Frame(detail_f, bg=CARD)
            bf.pack(fill="x", pady=(10, 0))
            tk.Button(bf, text="🗑 Sil", bg=ERR, fg="white", font=(FN, 9),
                      relief="flat", cursor="hand2", padx=10, pady=4,
                      command=self._delete).pack(side="right")

        self._load()

    def _load(self):
        for r in self.tree.get_children():
            self.tree.delete(r)
        self._duyurular = self.db.get_duyurular()
        for d in self._duyurular:
            onem_txt = "🔴" if d["onem"] == "onemli" else "🔵"
            tag = "onemli" if d["onem"] == "onemli" else ""
            self.tree.insert("", "end", iid=d["id"],
                             values=(d["baslik"], onem_txt, d["olusturma"][:10]),
                             tags=(tag,))

    def _show_detail(self, df):
        sel = self.tree.selection()
        if not sel:
            return
        id = int(sel[0])
        for d in self._duyurular:
            if d["id"] == id:
                self.detail_title.config(text=d["baslik"])
                self.detail_meta.config(
                    text=f"Tarih: {d['olusturma'][:16]}  |  Yazar: {d.get('yazar','—')}")
                self.detail_body.config(state="normal")
                self.detail_body.delete("1.0", "end")
                self.detail_body.insert("1.0", d.get("icerik",""))
                self.detail_body.config(state="disabled")
                break

    def _add(self):
        top = modal(self.parent, "Yeni Duyuru", 500, 380)
        body = tk.Frame(top, bg=SURF)
        body.pack(fill="both", expand=True, padx=20, pady=10)
        body.columnconfigure(1, weight=1)

        baslik_var = tk.StringVar()
        onem_var = tk.StringVar(value="normal")

        tk.Label(body, text="Başlık *", bg=SURF, fg=TXT2, font=(FN, 9), anchor="w").grid(
            row=0, column=0, sticky="w", pady=8, padx=(0, 10))
        ttk.Entry(body, textvariable=baslik_var, width=32).grid(row=0, column=1, sticky="ew", pady=8)

        tk.Label(body, text="Önem", bg=SURF, fg=TXT2, font=(FN, 9), anchor="w").grid(
            row=1, column=0, sticky="w", pady=8, padx=(0, 10))
        ttk.Combobox(body, textvariable=onem_var, values=["normal", "onemli"],
                     state="readonly", width=20).grid(row=1, column=1, sticky="w", pady=8)

        tk.Label(body, text="İçerik", bg=SURF, fg=TXT2, font=(FN, 9), anchor="w").grid(
            row=2, column=0, sticky="nw", pady=8, padx=(0, 10))
        icerik_text = tk.Text(body, bg=INPBG, fg=TXT, font=(FN, 10), relief="flat",
                               width=34, height=7, insertbackground=TXT)
        icerik_text.grid(row=2, column=1, sticky="ew", pady=8)

        def save():
            if not baslik_var.get():
                messagebox.showerror("Hata", "Başlık zorunludur.", parent=top)
                return
            self.db.add_duyuru({
                "baslik": baslik_var.get(), "icerik": icerik_text.get("1.0", "end").strip(),
                "onem": onem_var.get(), "kullanici_id": self.user["id"]
            })
            top.destroy()
            self._load()

        btn_f = tk.Frame(top, bg=SURF, pady=10)
        btn_f.pack(fill="x", padx=20)
        tk.Button(btn_f, text="Yayınla", bg=PRI, fg="white", font=(FN, 10, "bold"),
                  relief="flat", padx=14, pady=7, command=save, cursor="hand2").pack(side="right")
        tk.Button(btn_f, text="İptal", bg=CARD, fg=TXT2, font=(FN, 10),
                  relief="flat", padx=14, pady=7, command=top.destroy, cursor="hand2").pack(side="right", padx=(0, 8))

    def _delete(self):
        sel = self.tree.selection()
        if not sel:
            return
        if messagebox.askyesno("Onay", "Bu duyuruyu silmek istiyor musunuz?"):
            self.db.delete_duyuru(int(sel[0]))
            self._load()
            self.detail_title.config(text="")
            self.detail_meta.config(text="")
            self.detail_body.config(state="normal")
            self.detail_body.delete("1.0", "end")
            self.detail_body.config(state="disabled")


# ─────────────────────────────────────────────────────────────────
# KULLANICILAR
# ─────────────────────────────────────────────────────────────────
class KullanicilarView:
    def __init__(self, parent, db, user):
        self.parent = parent
        self.db = db
        self.user = user
        self._build()

    def _build(self):
        p = self.parent
        top = tk.Frame(p, bg=BG, pady=16, padx=20)
        top.pack(fill="x")
        tk.Label(top, text="Kullanıcı Yönetimi", bg=BG, fg=TXT, font=(FN, 16, "bold")).pack(side="left")
        tk.Button(top, text="＋  Yeni Kullanıcı", bg=PRI, fg="white",
                  font=(FN, 10, "bold"), relief="flat", cursor="hand2",
                  padx=14, pady=6, command=self._add).pack(side="right")

        cols = ("Ad Soyad", "Kullanıcı Adı", "Rol", "Telefon", "E-posta", "Durum", "Kayıt Tarihi")
        table_f = tk.Frame(p, bg=BG, padx=20)
        table_f.pack(fill="both", expand=True, pady=(8, 16))
        self.tree = make_table(table_f, cols)
        widths = [160, 130, 80, 120, 180, 70, 110]
        for c, w in zip(cols, widths):
            self.tree.heading(c, text=c)
            self.tree.column(c, width=w, anchor="center" if c not in ("Ad Soyad","E-posta") else "w")
        self._load()

        bf = tk.Frame(p, bg=BG, padx=20, pady=8)
        bf.pack(fill="x")
        tk.Button(bf, text="✏  Düzenle", bg=CARD2, fg=TXT, font=(FN, 10),
                  relief="flat", cursor="hand2", padx=12, pady=5,
                  command=self._edit).pack(side="left", padx=(0, 8))
        tk.Button(bf, text="⏸  Aktif/Pasif", bg=WARN, fg="white", font=(FN, 10),
                  relief="flat", cursor="hand2", padx=12, pady=5,
                  command=self._toggle).pack(side="left")

    def _load(self):
        for r in self.tree.get_children():
            self.tree.delete(r)
        for i, u in enumerate(self.db.get_kullanicilar()):
            rol_txt = "Yönetici" if u["rol"] == "admin" else "Sakin"
            durum_txt = "Aktif" if u["aktif"] else "Pasif"
            tag = ("even" if i % 2 else "odd") if u["aktif"] else "danger"
            self.tree.insert("", "end", iid=u["id"],
                             values=(u["ad_soyad"], u["kullanici_adi"], rol_txt,
                                     u.get("telefon",""), u.get("email",""),
                                     durum_txt, u.get("olusturma","")[:10]),
                             tags=(tag,))

    def _get_sel(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("Uyarı", "Bir kullanıcı seçin.")
            return None
        return int(sel[0])

    def _add(self):
        self._form(None)

    def _edit(self):
        id = self._get_sel()
        if id:
            self._form(id)

    def _form(self, id=None):
        data = {}
        if id:
            for u in self.db.get_kullanicilar():
                if u["id"] == id:
                    data = u
                    break
        title = "Kullanıcı Düzenle" if id else "Yeni Kullanıcı"
        top = modal(self.parent, title, 460, 420)
        body = tk.Frame(top, bg=SURF)
        body.pack(fill="both", expand=True, padx=20, pady=10)
        body.columnconfigure(1, weight=1)

        fields = {}
        rows_def = [
            ("Ad Soyad *", "ad_soyad", None),
            ("Kullanıcı Adı *", "kullanici_adi", None) if not id else ("Kullanıcı Adı", "kullanici_adi", None),
            ("Şifre" + (" (değiştirmek için girin)" if id else " *"), "sifre", None),
            ("Telefon", "telefon", None),
            ("E-posta", "email", None),
        ]
        for ri, (lbl_txt, key, opts) in enumerate(rows_def):
            tk.Label(body, text=lbl_txt, bg=SURF, fg=TXT2, font=(FN, 9), anchor="w", width=22).grid(
                row=ri, column=0, sticky="w", pady=7)
            var = tk.StringVar(value=str(data.get(key, "")) if key != "sifre" else "")
            w = ttk.Entry(body, textvariable=var, width=26,
                          show="●" if key == "sifre" else None)
            if id and key == "kullanici_adi":
                w.config(state="readonly")
            w.grid(row=ri, column=1, sticky="ew", pady=7)
            fields[key] = var

        ti = len(rows_def)
        tk.Label(body, text="Rol", bg=SURF, fg=TXT2, font=(FN, 9), anchor="w", width=22).grid(
            row=ti, column=0, sticky="w", pady=7)
        rol_var = tk.StringVar(value=data.get("rol", "sakin"))
        ttk.Combobox(body, textvariable=rol_var, values=["admin", "sakin"],
                     state="readonly", width=24).grid(row=ti, column=1, sticky="ew", pady=7)

        def save():
            d = {k: v.get() for k, v in fields.items()}
            if not d.get("ad_soyad"):
                messagebox.showerror("Hata", "Ad soyad zorunludur.", parent=top)
                return
            if not id and not d.get("sifre"):
                messagebox.showerror("Hata", "Şifre zorunludur.", parent=top)
                return
            d["rol"] = rol_var.get()
            if id:
                self.db.update_kullanici(id, d)
            else:
                if not d.get("kullanici_adi"):
                    messagebox.showerror("Hata", "Kullanıcı adı zorunludur.", parent=top)
                    return
                try:
                    self.db.add_kullanici(d)
                except Exception as e:
                    messagebox.showerror("Hata", f"Kullanıcı oluşturulamadı:\n{e}", parent=top)
                    return
            top.destroy()
            self._load()

        btn_f = tk.Frame(top, bg=SURF, pady=10)
        btn_f.pack(fill="x", padx=20)
        tk.Button(btn_f, text="Kaydet", bg=PRI, fg="white", font=(FN, 10, "bold"),
                  relief="flat", padx=14, pady=7, command=save, cursor="hand2").pack(side="right")
        tk.Button(btn_f, text="İptal", bg=CARD, fg=TXT2, font=(FN, 10),
                  relief="flat", padx=14, pady=7, command=top.destroy, cursor="hand2").pack(side="right", padx=(0, 8))

    def _toggle(self):
        id = self._get_sel()
        if not id:
            return
        if id == self.user["id"]:
            messagebox.showwarning("Uyarı", "Kendi hesabınızı devre dışı bırakamazsınız.")
            return
        for u in self.db.get_kullanicilar():
            if u["id"] == id:
                self.db.toggle_kullanici(id, 0 if u["aktif"] else 1)
                self._load()
                return


# ─────────────────────────────────────────────────────────────────
# GİRİŞ NOKTASI
# ─────────────────────────────────────────────────────────────────
def main():
    db = Database()
    seed_demo(db)
    root = tk.Tk()
    setup_styles()
    root.withdraw()

    def on_login(user):
        root.destroy()
        main_root = tk.Tk()
        setup_styles()
        set_icon(main_root)
        App(main_root, db, user)
        main_root.mainloop()

    login_root = root
    login_root.deiconify()
    LoginWindow(login_root, db, on_login)
    root.mainloop()


#buradaolacak 
# ─────────────────────────────────────────────────────────────────
# DEMO VERİ YÜKLEYİCİ
# ─────────────────────────────────────────────────────────────────
def seed_demo(db):
    """Demo verilerini yükler - ilk çalıştırmada otomatik çağrılır"""
    if db._q("SELECT COUNT(*) as c FROM daireler").fetchone()["c"] > 0:
        return  # Zaten veri var
    # Daireler
    for blok in ["A", "B"]:
        for no in range(1, 7):
            kat = (no - 1) // 2 + 1
            tip = ["1+1","2+1","2+1","3+1","2+1","3+1"][(no-1) % 6]
            m2 = [55, 75, 75, 95, 80, 100][(no-1) % 6]
            db.add_daire({"blok": blok, "daire_no": f"{blok}{no:02d}", "kat": kat, "tip": tip, "metrekare": m2})
    daireler = db.get_daireler()
    names = [("Ali","Yılmaz"),("Ayşe","Kaya"),("Mehmet","Demir"),("Fatma","Şahin"),
             ("Can","Özkan"),("Zeynep","Arslan"),("Murat","Çelik"),("Esra","Yıldız")]
    for i, (ad, soyad) in enumerate(names):
        if i < len(daireler):
            db.add_sakin({"daire_id": daireler[i]["id"], "ad": ad, "soyad": soyad,
                          "telefon": f"0532 {100+i*111:03d} {200+i*333:04d}",
                          "tipi": "malik" if i % 3 != 0 else "kiracı",
                          "giris_tarihi": f"202{3 + i % 2}-{(i%12)+1:02d}-01"})
    # Aidat tanımları (son 6 ay)
    from datetime import date
    today = date.today()
    for i in range(5, -1, -1):
        d = today.replace(day=1)
        ay = ((d.month - 1 - i) % 12) + 1
        yil = d.year + ((d.month - 1 - i) // 12)
        db.add_aidat_tanim({"yil": yil, "ay": ay, "tutar": 850 + (i * 50), "son_odeme_gunu": 10})
    # Ödemeler
    tanimlar = db.get_aidat_tanimlari()
    for t in tanimlar[2:]:  # Son 3 dönemi farklı yaptık
        for d in daireler[:8]:  # İlk 8 daire ödedi
            db.add_odeme({"daire_id": d["id"], "aidat_id": t["id"],
                          "tutar": t["tutar"], "odeme_tarihi": f"{t['yil']}-{t['ay']:02d}-0{(d['id']%7)+1}",
                          "odeme_yontemi": ["Nakit","EFT","Havale","Banka"][d["id"] % 4],
                          "kullanici_id": 1})
    # Harcamalar
    harcama_data = [
        (1, 1800, "2025-01-10", "Temizlik hizmeti - Ocak"),
        (2, 4200, "2025-01-18", "Elektrik faturası"),
        (3, 1100, "2025-01-25", "Su faturası"),
        (5, 3500, "2025-02-05", "Asansör bakımı"),
        (1, 1800, "2025-02-10", "Temizlik hizmeti - Şubat"),
        (4, 8000, "2025-02-15", "Güvenlik sistemi yenileme"),
        (6, 2500, "2025-03-01", "Bahçe bakımı"),
        (7, 1200, "2025-03-12", "Genel tadilat"),
    ]
    for kat_id, tutar, tarih, aciklama in harcama_data:
        db.add_harcama({"kategori_id": kat_id, "tutar": tutar, "tarih": tarih,
                        "aciklama": aciklama, "kullanici_id": 1})
    # Duyurular
    db.add_duyuru({"baslik": "Su Kesintisi Bildirimi",
                   "icerik": "18 Ocak Cumartesi günü saat 09:00-17:00 arası planlı su kesintisi yapılacaktır.",
                   "onem": "onemli", "kullanici_id": 1})
    db.add_duyuru({"baslik": "Yönetim Kurulu Toplantısı",
                   "icerik": "Aylık olağan yönetim kurulu toplantısı 25 Ocak Cuma saat 19:00'da yapılacaktır.",
                   "onem": "normal", "kullanici_id": 1})
    db.add_duyuru({"baslik": "Ortak Alan Temizliği",
                   "icerik": "Merdiven ve otopark temizliği her Pazartesi-Perşembe yapılmaktadır.",
                   "onem": "normal", "kullanici_id": 1})
if __name__ == "__main__":
    main()
