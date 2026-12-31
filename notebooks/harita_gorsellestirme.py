import io
import os
import re
import warnings
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

warnings.filterwarnings("ignore")

try:
    from google.colab import files
    COLAB_ORTAMI = True
except ImportError:
    COLAB_ORTAMI = False

import cartopy.crs as ccrs
import cartopy.feature as cfeature


# ==============================================================================
# 0. TÜRKÇE KARAKTER NORMALİZASYONU VE DOSYA SEÇİMİ
# ==============================================================================
def turkce_normalize(metin):
    """Turkce karakterleri ve kodlama bozukluklarini (? vb.) eslestirme icin temizler."""
    if pd.isna(metin):
        return ""
    s = str(metin).strip()
    degisim = {
        "İ": "I", "I": "I", "ı": "I", "i": "I",
        "Ş": "S", "ş": "S",
        "Ğ": "G", "ğ": "G",
        "Ü": "U", "ü": "U",
        "Ö": "O", "ö": "O",
        "Ç": "C", "ç": "C",
    }
    for eski, yeni in degisim.items():
        s = s.replace(eski, yeni)
    s = s.upper()
    # Harf, rakam ve bosluk disindaki (? vb.) karakterleri kaldirip tek bosluga indirge
    s = re.sub(r"[^A-Z0-9\s]", "", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def dosya_sec_veya_bul(varsayilan_ad, asama_basligi, izinli_uzantilar):
    if os.path.exists(varsayilan_ad):
        print(f"[OK] Klasorde bulundu, dogrudan okunuyor: {varsayilan_ad}")
        return varsayilan_ad, varsayilan_ad

    print("\n" + "=" * 78)
    print(asama_basligi)
    uzanti_str = " veya ".join(izinli_uzantilar)
    print(f"-> '{varsayilan_ad}' klasorde bulunamadi. Lutfen {uzanti_str} dosyasini secin:")
    print("=" * 78)

    if COLAB_ORTAMI:
        yuklenen = files.upload()
        if not yuklenen:
            raise FileNotFoundError(f"Dosya secilmedi: {asama_basligi}")
        dosya_adi = list(yuklenen.keys())[0]
        print(f"[OK] Dosya yuklendi: {dosya_adi}")
        return dosya_adi, io.BytesIO(yuklenen[dosya_adi])
    else:
        import tkinter as tk
        from tkinter import filedialog
        root = tk.Tk()
        root.withdraw()
        root.attributes("-topmost", True)
        filtre = [(f"Dosyalar ({uzanti_str})", " ".join(f"*{e}" for e in izinli_uzantilar)), ("Tum Dosyalar", "*.*")]
        yol = filedialog.askopenfilename(title=asama_basligi, filetypes=filtre)
        root.destroy()
        if not yol:
            raise FileNotFoundError(f"Dosya secilmedi: {asama_basligi}")
        return os.path.basename(yol), yol


# 1. EXCEL RAPORUNU OKU
rapor_ad, rapor_icerik = dosya_sec_veya_bul(
    varsayilan_ad="QAQC_4luHomojenlik_Pettitt_MK_ITA_Raporu.xlsx",
    asama_basligi="BOLUM 1/2: pamukkaleyl.py Excel Raporunu (.xlsx) Secin",
    izinli_uzantilar=[".xlsx"]
)
df_res = pd.read_excel(rapor_icerik, sheet_name="4_QAQC_ve_Ara_Hesaplar")

# 2. KOORDINAT DOSYASINI OKU
koord_ad, koord_icerik = dosya_sec_veya_bul(
    varsayilan_ad="202611111B60_Beni_Oku!!!.txt",
    asama_basligi="BOLUM 2/2: Istasyon Koordinat Dosyasini (.txt) Secin",
    izinli_uzantilar=[".txt"]
)

df_koord = None
for enc in ["cp1254", "utf-8", "latin1"]:
    try:
        if hasattr(koord_icerik, "seek"):
            koord_icerik.seek(0)
        df_koord = pd.read_csv(koord_icerik, sep="|", encoding=enc)
        break
    except Exception:
        continue

if df_koord is None:
    raise ValueError(f"Koordinat dosyasi okunamadi: {koord_ad}")

df_koord.columns = ["Istasyon_No", "Istasyon_Adi", "Il", "Ilce", "Enlem", "Boylam", "Rakim"]
df_koord["Enlem"] = pd.to_numeric(df_koord["Enlem"], errors="coerce")
df_koord["Boylam"] = pd.to_numeric(df_koord["Boylam"], errors="coerce")
df_koord["Istasyon_Key"] = df_koord["Istasyon_Adi"].apply(turkce_normalize)

# Yalnizca 14 standart sureyi filtrele
STANDART_SURELER = ["5dk", "10dk", "15dk", "30dk", "1sa", "2sa", "3sa", "4sa", "5sa", "6sa", "8sa", "12sa", "18sa", "24sa"]
df_std = df_res[df_res["Parametre"].isin(STANDART_SURELER)].copy()

def yon_kodu(metin):
    m = str(metin).lower()
    if "artan" in m:
        return 1
    elif "azalan" in m:
        return -1
    return 0

df_std["MK_Yon"] = df_std["MK_Sonuc"].apply(yon_kodu)
df_std["ITA_Yon"] = df_std["ITA_Sonuc"].apply(yon_kodu)
df_std["Sens_Yon"] = np.where(df_std["Sens_Slope"] > 0, 1, np.where(df_std["Sens_Slope"] < 0, -1, 0))
df_std["Istasyon_Key"] = df_std["Istasyon"].apply(turkce_normalize)

# Koordinatlarla eslestir (Eger ? kaynakli fark olursa ilk 5 harf benzerligini de dene)
koord_map = df_koord.set_index("Istasyon_Key")[["Enlem", "Boylam", "Il"]].to_dict("index")

def koord_bul(key):
    if key in koord_map:
        return koord_map[key]["Enlem"], koord_map[key]["Boylam"]
    # Yedek eslestirme: '?' nedeniyle dusen harfleri tolere etmek icin (orn. KOCAEL == KOCAELI)
    for k_ref, val in koord_map.items():
        if key[:5] == k_ref[:5] and len(key) >= 4:
            return val["Enlem"], val["Boylam"]
    return np.nan, np.nan

enlem_boylam = df_std["Istasyon_Key"].apply(koord_bul)
df_std["Enlem"] = [eb[0] for eb in enlem_boylam]
df_std["Boylam"] = [eb[1] for eb in enlem_boylam]

eslesen_istasyonlar = df_std.dropna(subset=["Enlem", "Boylam"])["Istasyon"].unique().tolist()
eslesmeyen_istasyonlar = df_std[df_std["Enlem"].isna()]["Istasyon"].unique().tolist()

print(f"\n[BILGI] Koordinati eslesen istasyonlar ({len(eslesen_istasyonlar)}): {eslesen_istasyonlar}")
if eslesmeyen_istasyonlar:
    print(f"[UYARI] Koordinati bulunamayan istasyonlar: {eslesmeyen_istasyonlar}")

# ==============================================================================
# GÖRSEL 1: ÖZET UYUM TABLOSU
# ==============================================================================
ozet_satirlar = []
for ist, g in df_std.groupby("Istasyon"):
    g = g.copy()
    artan_s = g[g["MK_Yon"] == 1]["Parametre"].tolist()
    azalan_s = g[g["MK_Yon"] == -1]["Parametre"].tolist()
    yok_sayi = int((g["MK_Yon"] == 0).sum())
    uc_uyum = int(((g["MK_Yon"] == g["ITA_Yon"]) & (g["ITA_Yon"] == g["Sens_Yon"])).sum())
    toplam_s = len(g)

    anlamli_not = ", ".join(artan_s) if artan_s else "-"
    if azalan_s:
        anlamli_not += f" | Azalan: {', '.join(azalan_s)}"

    ozet_satirlar.append({
        "İstasyon": ist,
        "↑ Artan": len(artan_s),
        "— Yok": yok_sayi,
        "↓ Azalan": len(azalan_s),
        "Anlamlı trend görülen süreler (MK)": anlamli_not,
        "Üç yöntemin uyumu": f"{uc_uyum}/{toplam_s}"
    })

df_ozet_tablo = pd.DataFrame(ozet_satirlar).sort_values("İstasyon")
df_ozet_tablo.to_excel("Tez_Ozet_Uyum_Tablosu.xlsx", index=False)
print("\n[OK] Görsel 1 tablosu kaydedildi: Tez_Ozet_Uyum_Tablosu.xlsx")
print(df_ozet_tablo.to_string(index=False))

# Harita altligi (Marmara sinirlari)
LON_MIN, LON_MAX = 25.4, 32.0
LAT_MIN, LAT_MAX = 39.8, 42.1

def harita_altligi_ciz(ax):
    ax.set_extent([LON_MIN, LON_MAX, LAT_MIN, LAT_MAX], crs=ccrs.PlateCarree())
    ax.add_feature(cfeature.LAND, facecolor="#e6e6e6", edgecolor="none")
    ax.add_feature(cfeature.OCEAN, facecolor="#d9eaf2")
    ax.add_feature(cfeature.LAKES, facecolor="#d9eaf2", edgecolor="#8ab4c9", linewidth=0.5)
    ax.add_feature(cfeature.COASTLINE, linewidth=0.7, edgecolor="#4d4d4d")
    ax.add_feature(cfeature.BORDERS, linestyle="-", linewidth=0.8, edgecolor="#333333")
    gl = ax.gridlines(draw_labels=True, linewidth=0.3, color="gray", alpha=0.5, linestyle="--")
    gl.top_labels = False
    gl.right_labels = False

# ==============================================================================
# GÖRSEL 2: İSTASYON BAZLI ÖZET HARİTA
# ==============================================================================
df_harita = df_std.dropna(subset=["Enlem", "Boylam"]).copy()
if not df_harita.empty:
    fig = plt.figure(figsize=(11, 7), dpi=300)
    ax = fig.add_subplot(1, 1, 1, projection=ccrs.PlateCarree())
    harita_altligi_ciz(ax)

    for ist, g in df_harita.groupby("Istasyon"):
        lat = g["Enlem"].iloc[0]
        lon = g["Boylam"].iloc[0]
        n_art = int((g["MK_Yon"] == 1).sum())
        n_aza = int((g["MK_Yon"] == -1).sum())

        if n_art > 0:
            boyut = 90 + (n_art * 30)
            ax.scatter(lon, lat, s=boyut, marker="^", color="#1a7f37", edgecolor="black", linewidth=0.9, zorder=5, transform=ccrs.PlateCarree())
            etiket = f"{ist} ({n_art})"
        elif n_aza > 0:
            boyut = 90 + (n_aza * 30)
            ax.scatter(lon, lat, s=boyut, marker="v", color="#c62828", edgecolor="black", linewidth=0.9, zorder=5, transform=ccrs.PlateCarree())
            etiket = f"{ist} ({n_aza})"
        else:
            ax.scatter(lon, lat, s=90, marker="o", color="#eab308", edgecolor="black", linewidth=0.9, zorder=5, transform=ccrs.PlateCarree())
            etiket = f"{ist} (0)"

        ax.text(lon + 0.08, lat + 0.04, etiket, fontsize=8.5, fontweight="bold",
                color="#111111", transform=ccrs.PlateCarree(), zorder=6)

    legend_el = [
        Line2D([0], [0], marker="^", color="w", label="En az bir sürede artan trend", markerfacecolor="#1a7f37", markeredgecolor="k", markersize=10),
        Line2D([0], [0], marker="v", color="w", label="Azalan trend", markerfacecolor="#c62828", markeredgecolor="k", markersize=10),
        Line2D([0], [0], marker="o", color="w", label="Hiçbir sürede trend yok", markerfacecolor="#eab308", markeredgecolor="k", markersize=8),
    ]
    ax.legend(handles=legend_el, title="Mann–Kendall (14 süre)", loc="lower left", frameon=True, facecolor="white", fontsize=8.5)
    plt.title("Maksimum Yağış Trend Sonuçlarının İstasyonlara Göre Özeti\n(Parantez içindeki sayılar anlamlı trend görülen süre sayısıdır)", fontsize=11, fontweight="bold")
    plt.tight_layout()
    plt.savefig("Sekil_Ozet_Harita_MK.png", dpi=300, bbox_inches="tight")
    plt.show()
    print("[OK] Kaydedildi: Sekil_Ozet_Harita_MK.png")
else:
    print("[UYARI] Haritada cizilecek koordinatli istasyon bulunamadi.")

# ==============================================================================
# GÖRSEL 3: 3'LÜ KARŞILAŞTIRMA HARİTASI (YALNIZCA MEVCUT SÜRELER İÇİN)
# ==============================================================================
def uclu_harita_ciz(sure):
    df_s = df_harita[df_harita["Parametre"] == sure].copy()
    if df_s.empty:
        return  # Veri yoksa sessizce atla

    fig, axes = plt.subplots(1, 3, figsize=(16, 5.8), dpi=300, subplot_kw={"projection": ccrs.PlateCarree()})
    paneller = [
        ("(a) Mann–Kendall", "MK_Yon"),
        ("(b) Şen Yenilikçi Trend Analizi", "ITA_Yon"),
        ("(c) Sen's Slope", "Sens_Yon"),
    ]

    for ax, (baslik, kolon) in zip(axes, paneller):
        harita_altligi_ciz(ax)
        n_art = int((df_s[kolon] == 1).sum())
        n_yok = int((df_s[kolon] == 0).sum())
        n_aza = int((df_s[kolon] == -1).sum())

        for _, r in df_s.iterrows():
            if r[kolon] == 1:
                ax.scatter(r["Boylam"], r["Enlem"], s=110, marker="^", color="#1a7f37", edgecolor="black", linewidth=0.8, zorder=5)
            elif r[kolon] == -1:
                ax.scatter(r["Boylam"], r["Enlem"], s=110, marker="v", color="#c62828", edgecolor="black", linewidth=0.8, zorder=5)
            else:
                ax.scatter(r["Boylam"], r["Enlem"], s=75, marker="o", color="#eab308", edgecolor="black", linewidth=0.8, zorder=5)

        ax.set_title(baslik, fontsize=11, fontweight="bold", pad=8)
        ax.text(0.03, 0.04, f"Artan: {n_art}  Yok: {n_yok}  Azalan: {n_aza}",
                transform=ax.transAxes, fontsize=8.5, fontweight="bold",
                bbox=dict(boxstyle="round,pad=0.3", facecolor="white", edgecolor="#555555", alpha=0.9))

    ortak_lejant = [
        Line2D([0], [0], marker="^", color="w", label="Artan trend", markerfacecolor="#1a7f37", markeredgecolor="k", markersize=10),
        Line2D([0], [0], marker="o", color="w", label="Trend yok", markerfacecolor="#eab308", markeredgecolor="k", markersize=9),
        Line2D([0], [0], marker="v", color="w", label="Azalan trend", markerfacecolor="#c62828", markeredgecolor="k", markersize=10),
    ]
    fig.legend(handles=ortak_lejant, loc="lower center", ncol=3, frameon=False, fontsize=10, bbox_to_anchor=(0.5, 0.01))
    fig.suptitle(f"{sure} Süreli Maksimum Yağışlara Ait Trend Sonuçlarının İstasyonlara Göre Dağılımı", fontsize=13, fontweight="bold", y=0.98)
    plt.tight_layout(rect=[0, 0.06, 1, 0.93])
    cikti = f"Sekil_3lu_Karsilastirma_{sure}.png"
    plt.savefig(cikti, dpi=300, bbox_inches="tight")
    plt.show()
    print(f"[OK] Kaydedildi: {cikti}")

# Verisi bulunan tum sureler icin ciz (or. 18sa ve 24sa varsa cizer, yoksa atlar)
for s in ["18sa", "24sa"]:
    uclu_harita_ciz(s)
