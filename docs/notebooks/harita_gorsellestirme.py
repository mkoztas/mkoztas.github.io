import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import matplotlib.patches as mpatches
import re

# Marmara haritasi altligi icin (Colab'da kurulu degilse otomatik kurar)
try:
    import cartopy.crs as ccrs
    import cartopy.feature as cfeature
    CARTOPY_VAR = True
except ImportError:
    !pip -q install cartopy
    import cartopy.crs as ccrs
    import cartopy.feature as cfeature
    CARTOPY_VAR = True

# 1. KOORDINAT DOSYASINI OKUMA (202611111B60_Beni_Oku!!!.txt)
# Colab'da dosya panelinde yukluyse dogrudan adini yazabilirsiniz
KOORD_DOSYASI = "202611111B60_Beni_Oku!!!.txt"
RAPOR_XLSX = "QAQC_4luHomojenlik_Pettitt_MK_ITA_Raporu.xlsx"

# Turkce karakter bozulmalarini onlemek icin encoding denemesi
for enc in ["cp1254", "utf-8", "latin1"]:
    try:
        df_koord = pd.read_csv(KOORD_DOSYASI, sep="|", encoding=enc)
        break
    except Exception:
        continue

df_koord.columns = ["Istasyon_No", "Istasyon_Adi", "Il", "Ilce", "Enlem", "Boylam", "Rakim"]
df_koord["Enlem"] = pd.to_numeric(df_koord["Enlem"], errors="coerce")
df_koord["Boylam"] = pd.to_numeric(df_koord["Boylam"], errors="coerce")
df_koord["Istasyon_Key"] = df_koord["Istasyon_Adi"].astype(str).str.strip().str.upper()

# 2. EXCEL RAPORUNU OKUMA
df_res = pd.read_excel(RAPOR_XLSX, sheet_name="4_QAQC_ve_Ara_Hesaplar")

# Yalnizca 14 standart sureyi filtrele
STANDART_SURELER = ["5dk", "10dk", "15dk", "30dk", "1sa", "2sa", "3sa", "4sa", "5sa", "6sa", "8sa", "12sa", "18sa", "24sa"]
df_std = df_res[df_res["Parametre"].isin(STANDART_SURELER)].copy()

# Yon kodlayici: +1 (Artan), -1 (Azalan), 0 (Trend Yok)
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
df_std["Istasyon_Key"] = df_std["Istasyon"].astype(str).str.strip().str.upper()

# Koordinatlarla eslestir
df_merged = pd.merge(
    df_std,
    df_koord[["Istasyon_Adi", "Enlem", "Boylam", "Il", "Istasyon_Key"]],
    on="Istasyon_Key",
    how="left"
)

# ==============================================================================
# GÖRSEL 1: ÖZET UYUM TABLOSU (WhatsApp Image 22.32.26 (1).jpeg formatı)
# ==============================================================================
ozet_satirlar = []
for ist, g in df_merged.groupby("Istasyon"):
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
print("[OK] Görsel 1 tablosu kaydedildi: Tez_Ozet_Uyum_Tablosu.xlsx")
display(df_ozet_tablo)

# Ortak Marmara harita sinirlari (koordinat dosyanizdaki 21 istasyona gore)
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
# GÖRSEL 2: İSTASYON BAZLI ÖZET HARİTA (WhatsApp Image 22.32.26 (2).jpeg formatı)
# ==============================================================================
fig = plt.figure(figsize=(11, 7), dpi=300)
ax = fig.add_subplot(1, 1, 1, projection=ccrs.PlateCarree())
harita_altligi_ciz(ax)

for ist, g in df_merged.dropna(subset=["Enlem", "Boylam"]).groupby("Istasyon"):
    lat = g["Enlem"].iloc[0]
    lon = g["Boylam"].iloc[0]
    n_art = int((g["MK_Yon"] == 1).sum())
    n_aza = int((g["MK_Yon"] == -1).sum())

    if n_art > 0:
        boyut = 70 + (n_art * 28)  # Artan sure sayisina gore buyuyen ucgen
        ax.scatter(lon, lat, s=boyut, marker="^", color="#1a7f37", edgecolor="black", linewidth=0.8, zorder=5, transform=ccrs.PlateCarree())
        etiket = f"{ist} ({n_art})"
    elif n_aza > 0:
        boyut = 70 + (n_aza * 28)
        ax.scatter(lon, lat, s=boyut, marker="v", color="#c62828", edgecolor="black", linewidth=0.8, zorder=5, transform=ccrs.PlateCarree())
        etiket = f"{ist} ({n_aza})"
    else:
        ax.scatter(lon, lat, s=75, marker="o", color="#eab308", edgecolor="black", linewidth=0.8, zorder=5, transform=ccrs.PlateCarree())
        etiket = f"{ist} (0)"

    ax.text(lon + 0.06, lat + 0.03, etiket, fontsize=7.5, fontweight="bold",
            color="#222222", transform=ccrs.PlateCarree(), zorder=6)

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

# ==============================================================================
# GÖRSEL 3: 3'LÜ KARŞILAŞTIRMA HARİTASI (WhatsApp Image 22.32.26.jpeg formatı)
# ==============================================================================
def uclu_harita_ciz(sure="18sa"):
    df_s = df_merged[(df_merged["Parametre"] == sure)].dropna(subset=["Enlem", "Boylam"]).copy()
    if df_s.empty:
        print(f"[UYARI] {sure} icin veri bulunamadi.")
        return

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
                ax.scatter(r["Boylam"], r["Enlem"], s=95, marker="^", color="#1a7f37", edgecolor="black", linewidth=0.7, zorder=5)
            elif r[kolon] == -1:
                ax.scatter(r["Boylam"], r["Enlem"], s=95, marker="v", color="#c62828", edgecolor="black", linewidth=0.7, zorder=5)
            else:
                ax.scatter(r["Boylam"], r["Enlem"], s=65, marker="o", color="#eab308", edgecolor="black", linewidth=0.7, zorder=5)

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

# Istediginiz sureleri buraya yazabilirsiniz (or. 30dk, 1sa, 18sa, 24sa)
uclu_harita_ciz("18sa")
uclu_harita_ciz("24sa")
