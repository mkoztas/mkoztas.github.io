---
search:
  exclude: true
meta:
- name: robots
    content: noindex, nofollow, noarchive, noimageindex
- name: googlebot
    content: noindex, nofollow, noarchive
- name: bingbot
    content: noindex, nofollow, noarchive
---
<meta name="robots" content="noindex, nofollow, noarchive, noimageindex">
<meta name="googlebot" content="noindex, nofollow, noarchive">

# Verilerin Hazırlanması, Kalite Kontrolü (QA/QC), Homojenlik ve Trend Analizi  
<a href="https://colab.research.google.com/github/mkoztas/mkoztas.github.io/blob/main/docs/notebooks/pamukkaleyl.ipynb" target="_blank" rel="noopener">
  <img src="https://colab.research.google.com/assets/colab-badge.svg" alt="Open In Colab"/>
</a>  
   
Bu bölümde, Meteoroloji Genel Müdürlüğü'nden (MGM) temin edilen ham gözlem verilerinin iklim değişikliği trend analizlerine hazır hale getirilmesi ve istatistiksel olarak değerlendirilmesi için uygulanan **QA/QC $\rightarrow$ Homojenlik $\rightarrow$ Otokorelasyon & TFPW $\rightarrow$ Mann-Kendall & Sen's Slope** veri işleme akışı yer almaktadır.

---

## 1. Veri Yapısı ve Girdi Dosyalarının Tanımlanması

Analiz hattında iki farklı zaman ölçeğinde ve formatta ham veri seti kullanılmaktadır. Google Colab çalışma ortamı açıldığında ilgili dizindeki veya GitHub veri havuzundaki dosyalar otomatik olarak algılanır:

| Veri Seti Türü | Dosya Formatı | Gerekli Dosya İçeriği ve Sütun Yapısı | Kullanım Amacı |
| :--- | :---: | :--- | :--- |
| **Standart Süreli Maksimum Yağışlar** | `.xlsx` veya `.csv` | MGM `TABLO` sayfası formatı. İlk sütunda **Gözlem Yılı**, devam eden 14 sütunda **5, 10, 15, 30 dk** ve **1, 2, 3, 4, 5, 6, 8, 12, 18, 24 saatlik** maksimum yağış değerleri ($\text{mm}$). | Kısa ve orta süreli ekstrem yağış şiddeti (IDF) ve konvektif yağış trendlerinin analizi. |
| **Günlük Sıcaklık ve Toplam Yağış Zaman Serileri** | `.txt` | MGM boru ayraçlı (`\|`) metin dosyası (UTF-8 veya cp1254). Sütunlar: `Istasyon_No \| Istasyon_Adi \| YIL \| AY \| GUN \| DEGER` ($T_{\text{ort}}, T_{\max}, T_{\min}$ [$^\circ\text{C}$] veya Toplam Yağış [$\text{mm}$]). | Yıllık toplam yağış, günlük maksimum yağış ($Rx1day$), yıllık ortalama/maksimum sıcaklık ve mevsimsel serilerin türetilmesi. |
| **İstasyon Üstveri (Metadata) Dosyası** | `.txt` veya `.csv` | İstasyon No - İstasyon Adı - İl - İlçe - Enlem - Boylam - Rakım bilgilerini içeren referans tablosu. | Mekânsal haritalama (QGIS/Matplotlib) ve istasyon tarihçesi (yer/cihaz değişikliği) kontrolü. |

> **Önemli Metodolojik Not:** İklim değişikliği trend analizlerinde yağış ve sıcaklık zaman serileri istatistiksel olarak birbirinden **bağımsız (tek değişkenli)** şekilde analiz edilir. Tamamlanmamış güncel yıl kayıtları (ör. 2026 yılı kısmi ayları) yıllık ortalama ve ekstrem hesaplarında yapay sapma oluşturmaması için otomatik olarak dışlanır (`YIL <= 2025`).

---

## 2. Uluslararası QA/QC ve İstatistiksel İş Akışı Kriterleri

Ham meteorolojik veriler trend testlerine sokulmadan önce aşağıdaki 5 aşamalı bilimsel denetimden geçirilir:

1. **Minimum Gözlem Süresi ($N \ge 30$ Yıl):** Dünya Meteoroloji Örgütü (**WMO-No. 1203**, *Guidelines on the Calculation of Climate Normals*) uyarınca atmosferik doğal salınımların uzun dönemli iklim trendiyle karışmaması için en az 30 yıllık veri şarttır.
2. **Eksik Veri Toleransı ($<\%10$ Kuralı):** **WMO-No. 100** (*Guide to Climatological Practices*) ve **Klein Tank vd. (2002)** standartlarına göre:
   * Günlük sıcaklık serilerinde bir ayda **5 günden fazla** eksik veri varsa o ay geçersiz (`NaN`) sayılır; bir yılda geçerli gün sayısı **330 günün altındaysa** o yıl hesaplamaya dahil edilmez.
   * Yağış serilerinde negatif değer ($P < 0$) ve süre monotonluğu ($P_{5\text{dk}} \le P_{10\text{dk}} \le \dots \le P_{24\text{sa}}$) kontrol edilir.
3. **4'lü Homojenlik Değerlendirmesi (Wijngaard vd., 2003) ve Pettitt Bazlı Uygulama:**
   * Her seri için **Pettitt**, **SNHT**, **Buishand Range** ve **Von Neumann Oranı** testleri ($\alpha = 0.01$) birlikte çalıştırılarak serinin genel sınıfı (`Useful`: 0–1 kırılma, `Doubtful`: 2 kırılma, `Suspect`: 3–4 kırılma) raporlanır.
   * Sıcaklık serilerinde doğal ısınma eğiliminin yapay kırılma olarak algılanmaması için Sen's Slope eğimi geçici olarak çıkarılır ve testler kalıntılar (*residuals*) üzerinde uygulanır.
   * Uygulama adımında parametrik olmayan **Pettitt testi** ($p < 0.01$) anlamlı kırılma verirse, kırılma öncesi dönem ortalaması kırılma sonrası modern dönem ortalamasına (yağışta oransal $k$, sıcaklıkta fark $\Delta T$ ile) eşitlenir.
4. **Lag-1 Otokorelasyon ($r_1$) ve Koşullu TFPW (Yue vd., 2002):**
   * 1. dereceden otokorelasyon katsayısı ($r_1$), $\%95$ güven aralığı $\left[\frac{-1 - 1.96\sqrt{n-2}}{n-1},\; \frac{-1 + 1.96\sqrt{n-2}}{n-1}\right]$ ile karşılaştırılır. Güven aralığı dışında anlamlı otokorelasyon varsa **Trend-Free Pre-Whitening (TFPW)** uygulanır; yoksa orijinal seri korunur.
5. **Mann-Kendall ($Z, p$) ve Sen's Slope ($\beta$):**
   * Nihai seri üzerinde çift yönlü Mann-Kendall trend anlamlılığı ($\alpha = 0.05$) ve birim zamandaki değişim hızı ($\text{mm/yıl}$ veya $^\circ\text{C/yıl}$) hesaplanır.

---

## 3. Otomatik Çalışan Uçtan Uca Python İş Akışı (`verihazirlik.py`)

Aşağıdaki kod, kullanıcıyı dosya yükleme diyalog kutularıyla uğraştırmadan çalışma dizinindeki (veya doğrudan GitHub deposundaki) `.txt` ve `.xlsx` dosyalarını otomatik algılar; **QA/QC $\rightarrow$ 4'lü Homojenlik Raporu + Pettitt Homojenleştirme $\rightarrow$ Lag-1 Otokorelasyon $\rightarrow$ TFPW $\rightarrow$ Mann-Kendall & Sen's Slope** adımlarını tüm ara hesaplamalarıyla birlikte konsola yazdırır.

```python
import os
import glob
import urllib.request
import numpy as np
import pandas as pd
from scipy import stats

# ==============================================================================
# 1. İSTATİSTİKSEL TESTLER (4'LÜ WIJNGAARD + PETTITT UYGULAMA + TFPW + MK)
# ==============================================================================
def sens_slope(t, x):
    """Sen's Egimi: Tum ikili noktalar arasindaki egimlerin medyani."""
    egimler = [
        (x[j] - x[i]) / (t[j] - t[i])
        for i in range(len(x))
        for j in range(i + 1, len(x))
        if t[j] != t[i]
    ]
    return float(np.median(egimler))


def pettitt_testi(yillar, x, alpha=0.01):
    """1. Test: Parametrik olmayan Pettitt homojenlik testi."""
    n = len(x)
    r = stats.rankdata(x)
    k = np.arange(1, n)
    u = 2 * np.cumsum(r[:-1]) - k * (n + 1)
    idx = int(np.argmax(np.abs(u)))
    K = float(np.abs(u[idx]))
    p = min(2.0 * np.exp((-6.0 * (K ** 2)) / (n ** 3 + n ** 2)), 1.0)
    return (p < alpha), round(K, 2), round(float(p), 4), int(yillar[idx])


def snht_testi(yillar, x, alpha=0.01, n_sim=2000, seed=42):
    """2. Test: Standart Normal Homojenlik Testi (SNHT - Uclara duyarli)."""
    n = len(x)
    z = (x - np.mean(x)) / np.std(x, ddof=1)
    k = np.arange(1, n)
    csum = np.cumsum(z[:-1])
    z1 = csum / k
    z2 = (np.sum(z) - csum) / (n - k)
    t_vals = k * (z1 ** 2) + (n - k) * (z2 ** 2)
    T_obs, idx = float(np.max(t_vals)), int(np.argmax(t_vals))

    rng = np.random.default_rng(seed)
    sim_data = rng.standard_normal((n_sim, n))
    sim_data = (sim_data - sim_data.mean(axis=1, keepdims=True)) / sim_data.std(axis=1, ddof=1, keepdims=True)
    csum_sim = np.cumsum(sim_data[:, :-1], axis=1)
    z1_sim = csum_sim / k
    z2_sim = (np.sum(sim_data, axis=1, keepdims=True) - csum_sim) / (n - k)
    T_sim = np.max(k * (z1_sim ** 2) + (n - k) * (z2_sim ** 2), axis=1)
    p = float(np.mean(T_sim >= T_obs))
    return (p < alpha), round(T_obs, 2), round(p, 4), int(yillar[idx])


def buishand_testi(yillar, x, alpha=0.01, n_sim=2000, seed=42):
    """3. Test: Buishand Araligi (Range) Testi (Ortaya duyarli)."""
    n = len(x)
    s_std = np.std(x, ddof=1)
    sk = np.cumsum(x - np.mean(x))
    R_obs = float((np.max(sk) - np.min(sk)) / s_std)
    idx = int(np.argmax(np.abs(sk[:-1])))

    rng = np.random.default_rng(seed)
    sim_data = rng.standard_normal((n_sim, n))
    sk_sim = np.cumsum(sim_data - sim_data.mean(axis=1, keepdims=True), axis=1)
    R_sim = (np.max(sk_sim, axis=1) - np.min(sk_sim, axis=1)) / sim_data.std(axis=1, ddof=1)
    p = float(np.mean(R_sim >= R_obs))
    return (p < alpha), round(R_obs, 2), round(p, 4), int(yillar[idx])


def von_neumann_testi(x, alpha=0.01):
    """4. Test: Von Neumann Orani Testi (Genel ardisik tutarlilik)."""
    n = len(x)
    num = np.sum(np.diff(x) ** 2)
    den = np.sum((x - np.mean(x)) ** 2)
    N_stat = float(num / den)
    z_vn = (N_stat - 2.0) / np.sqrt(4.0 * (n - 2.0) / ((n + 1.0) * (n - 1.0)))
    p = float(stats.norm.cdf(z_vn))
    return (p < alpha), round(N_stat, 3), round(p, 4)


def dortlu_homojenlik_degerlendir(yillar, x, alpha=0.01):
    """Wijngaard vd. (2003) 4'lu test matrisini calistirip tum sonuclari raporlar."""
    pet_kir, pet_k, pet_p, pet_yil = pettitt_testi(yillar, x, alpha)
    snh_kir, snh_t, snh_p, snh_yil = snht_testi(yillar, x, alpha)
    bui_kir, bui_r, bui_p, bui_yil = buishand_testi(yillar, x, alpha)
    von_kir, von_n, von_p = von_neumann_testi(x, alpha)

    kirilma_sayisi = sum([pet_kir, snh_kir, bui_kir, von_kir])
    if kirilma_sayisi <= 1:
        sinif = "Useful (Kullanilabilir)"
    elif kirilma_sayisi == 2:
        sinif = "Doubtful (Supheli)"
    else:
        sinif = "Suspect (Kuskulu)"

    return {
        "pet_kir": pet_kir, "pet_k": pet_k, "pet_p": pet_p, "pet_yil": pet_yil,
        "snh_kir": snh_kir, "snh_t": snh_t, "snh_p": snh_p, "snh_yil": snh_yil,
        "bui_kir": bui_kir, "bui_r": bui_r, "bui_p": bui_p, "bui_yil": bui_yil,
        "von_kir": von_kir, "von_n": von_n, "von_p": von_p,
        "kirilma_sayisi": kirilma_sayisi,
        "sinif": sinif
    }


def tek_istasyon_homojenlestir(yillar, x, kirilma_yili, tip="yagis"):
    """Pettitt kirilmasi varsa kirilma oncesini kirilma sonrasina esitler."""
    once = yillar <= kirilma_yili
    sonra = yillar > kirilma_yili
    n_once, n_sonra = int(np.sum(once)), int(np.sum(sonra))

    if n_once < 3 or n_sonra < 3:
        return x, None, "Kirilma oncesi/sonrasi yetersiz yil (< 3), duzeltme uygulanmadi."

    ort_once, ort_sonra = float(np.mean(x[once])), float(np.mean(x[sonra]))

    if tip == "yagis":
        k_katsayi = ort_sonra / ort_once
        x_yeni = np.where(once, x * k_katsayi, x)
        formul_metni = f"Oransal Esitleme: k = Ort_Sonra ({ort_sonra:.2f}) / Ort_Once ({ort_once:.2f}) = {k_katsayi:.4f}"
        kisa_faktor = f"k={k_katsayi:.4f}"
    else:
        dt_fark = ort_sonra - ort_once
        x_yeni = np.where(once, x + dt_fark, x)
        formul_metni = f"Fark Esitleme: dT = Ort_Sonra ({ort_sonra:.2f}) - Ort_Once ({ort_once:.2f}) = {dt_fark:+.3f} °C"
        kisa_faktor = f"dT={dt_fark:+.3f}"

    detay = {
        "Once_Yil_Sayisi": n_once, "Sonra_Yil_Sayisi": n_sonra,
        "Once_Ortalama": round(ort_once, 3), "Sonra_Ortalama": round(ort_sonra, 3),
        "Kisa_Faktor": kisa_faktor
    }
    return x_yeni, detay, formul_metni


def lag1_otokorelasyon(x):
    """1. dereceden otokorelasyon katsayisi (r1) ve %95 guven sinirlari."""
    n = len(x)
    xm = np.mean(x)
    payda = np.sum((x - xm) ** 2)
    r1 = float(np.sum((x[:-1] - xm) * (x[1:] - xm)) / payda) if payda != 0 else 0.0
    sinir = 1.96 * np.sqrt(n - 2) / (n - 1)
    alt, ust = (-1.0 / (n - 1)) - sinir, (-1.0 / (n - 1)) + sinir
    return round(r1, 4), round(float(alt), 4), round(float(ust), 4), (r1 < alt or r1 > ust)


def mann_kendall_hesapla(x):
    """Klasik Mann-Kendall S istatistigi, bag duzeltmeli Z skoru ve cift yonlu p-degeri."""
    n = len(x)
    s = sum(int(np.sum(np.sign(x[k + 1:] - x[k]))) for k in range(n - 1))
    _, counts = np.unique(x, return_counts=True)
    ties = counts[counts > 1]
    var_s = (n * (n - 1) * (2 * n + 5) - np.sum(ties * (ties - 1) * (2 * ties + 5))) / 18.0
    z = (s - 1.0) / np.sqrt(var_s) if s > 0 else ((s + 1.0) / np.sqrt(var_s) if s < 0 else 0.0)
    p = float(2.0 * (1.0 - stats.norm.cdf(abs(z))))
    return s, round(float(z), 4), round(p, 4)


def seriyi_adim_adim_incele(seri_adi, yillar, x, tip="yagis", trend_arindir_hom=False):
    """4'lu homojenlik testini raporlar, Pettitt bazli uygulama ile TFPW-MK calistirir."""
    print("\n" + "-" * 78)
    print(f"SERİ İNCELEMESİ: {seri_adi}")
    print("-" * 78)

    mask = ~np.isnan(x)
    y, v = np.asarray(yillar)[mask], np.asarray(x, dtype=float)[mask]

    print(f"[Asama 1 - QA/QC Veri Kontrolu] Periyot: {int(y.min())}-{int(y.max())} | Gecerli Yil (N): {len(y)}")
    if len(y) < 30:
        print("  -> KARAR: RED (WMO-No. 100 standardina gore N >= 30 sarti saglanamadi).")
        return None

    if trend_arindir_hom:
        b_tr = sens_slope(y, v)
        v_test = v - b_tr * (y - y[0])
        print(f"[Asama 2 - 4'lu Homojenlik (Wijngaard vd., 2003)] Isinma egimi ({b_tr:+.4f} °C/yil) cikarilarak kalintilar test edildi:")
    else:
        v_test = v
        print("[Asama 2 - 4'lu Homojenlik (Wijngaard vd., 2003)] Ham seri uzerinde testler calistirildi (alpha = 0.01):")

    h = dortlu_homojenlik_degerlendir(y, v_test, alpha=0.01)
    print(f"  1) Pettitt Testi     : K={h['pet_k']} | p={h['pet_p']} | Yil={h['pet_yil']} -> {'KIRILMA VAR' if h['pet_kir'] else 'Homojen'}")
    print(f"  2) SNHT Testi        : T={h['snh_t']} | p={h['snh_p']} | Yil={h['snh_yil']} -> {'KIRILMA VAR' if h['snh_kir'] else 'Homojen'}")
    print(f"  3) Buishand Range    : R={h['bui_r']} | p={h['bui_p']} | Yil={h['bui_yil']} -> {'KIRILMA VAR' if h['bui_kir'] else 'Homojen'}")
    print(f"  4) Von Neumann Orani : N={h['von_n']} | p={h['von_p']} -> {'KIRILMA VAR' if h['von_kir'] else 'Homojen'}")
    print(f"  -> Wijngaard Sinifi  : {h['kirilma_sayisi']}/4 kirilma -> {h['sinif']}")

    print("[Asama 3 - Uygulama Karari (Pettitt Bazli)]")
    if h["pet_kir"]:
        k_yil = h["pet_yil"]
        v_duz, detay, formul_aciklama = tek_istasyon_homojenlestir(y, v, k_yil, tip=tip)
        if detay is not None:
            print(f"  -> Pettitt p ({h['pet_p']}) < 0.01: {k_yil} yili icin duzeltme uygulandi -> {formul_aciklama}")
            v = v_duz
            uygulama_notu = f"Pettitt Kirilma ({k_yil}) -> {detay['Kisa_Faktor']}"
        else:
            uygulama_notu = formul_aciklama
    else:
        print(f"  -> Pettitt p ({h['pet_p']}) >= 0.01: Seri homojen kabul edildi, duzeltme yapilmadi.")
        uygulama_notu = f"Pettitt Homojen (p={h['pet_p']})"

    r1, alt_s, ust_s, otokor_var = lag1_otokorelasyon(v)
    print(f"[Asama 4 - Lag-1 Otokorelasyon & TFPW] r1 = {r1} | %95 Guven Araligi: [{alt_s}, {ust_s}]")

    t_float = np.asarray(y, dtype=float)
    if otokor_var:
        beta0 = sens_slope(t_float, v)
        y_detrend = v - beta0 * t_float
        r1_d, _, _, _ = lag1_otokorelasyon(y_detrend)
        v_final = (y_detrend[1:] - r1_d * y_detrend[:-1]) + beta0 * t_float[1:]
        t_final = t_float[1:]
        mk_yontem = "TFPW + MK"
        print(f"  -> Anlamli otokorelasyon VAR: TFPW uygulandi (beta0={beta0:.4f}, r1*={r1_d}).")
    else:
        v_final, t_final, mk_yontem = v, t_float, "Klasik MK"
        print("  -> Anlamli otokorelasyon YOK: Klasik MK uygulandi.")

    s_ist, z_skor, p_mk = mann_kendall_hesapla(v_final)
    beta_son = round(sens_slope(t_final, v_final), 4)
    birim = "mm/yil" if tip == "yagis" else "°C/yil"
    sonuc_karar = ("Artan Trend (Anlamli)" if z_skor > 0 else "Azalan Trend (Anlamli)") if p_mk < 0.05 else "Trend Yok"
    print(f"[Asama 5 - Mann-Kendall & Sen's Slope] Z = {z_skor} | p = {p_mk} | Egim = {beta_son:+.4f} {birim} -> {sonuc_karar}")

    return {
        "Seri": seri_adi, "N_Yil": len(y), "Pettitt_p": h["pet_p"],
        "SNHT_p": h["snh_p"], "Buishand_p": h["bui_p"], "VonNeumann_p": h["von_p"],
        "Wijngaard_Sinif": f"{h['kirilma_sayisi']}/4 - {h['sinif']}",
        "Uygulama (Pettitt)": uygulama_notu, "Lag1_r1": r1,
        "MK_Yontem": mk_yontem, "MK_Z": z_skor, "MK_p": p_mk,
        "Sens_Slope": beta_son, "Sonuc": sonuc_karar
    }


# ==============================================================================
# 2. OTOMATİK DOSYA ALGILAMA VE ÇALIŞTIRMA (DİYALOG KUTUSU GEREKTİRMEZ)
# ==============================================================================
def veri_dosyalarini_bul():
    """Calisma dizinindeki .txt ve .xlsx/.csv dosyalarini otomatik toplar."""
    txt_listesi = sorted(glob.glob("**/*.txt", recursive=True))
    # README veya Beni_Oku dosyalarini haric tut
    txt_listesi = [f for f in txt_listesi if "beni_oku" not in f.lower() and "readme" not in f.lower()]
    std_listesi = sorted(glob.glob("**/*.xlsx", recursive=True) + glob.glob("**/*.csv", recursive=True))
    return txt_listesi, std_listesi


def main():
    txt_dosyalar, std_dosyalar = veri_dosyalarini_bul()
    sonuclar = []

    for txt_yol in txt_dosyalar:
        try:
            df_t = pd.read_
