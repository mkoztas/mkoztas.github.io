import io
import os
import numpy as np
import pandas as pd
from scipy import stats

try:
    from google.colab import files
    COLAB_ORTAMI = True
except ImportError:
    COLAB_ORTAMI = False


# ==============================================================================
# 0. KOD İÇİNDE HAZIR MİNİ TEST VERİ SETLERİ (ELLE DOĞRULAMA İÇİN, N = 6)
# ==============================================================================
HAZIR_MINI_SETLER = {
    "set1_standart_sureli_max_yagis": {
        "yillar": np.array([2020, 2021, 2022, 2023, 2024, 2025]),
        "degerler": np.array([2.0, 2.0, 2.0, 6.0, 7.0, 5.0]),
        "tip": "yagis",
        "alt_sinir": 0.0,
        "ust_sinir": 500.0,
        "aciklama": "t=3 (2022) sonrasi ani sicrama (2 -> 6 mm) iceren oransal homojenizasyon ornegi"
    },
    "set2_gunluk_veri_maksimum_sicakliklar": {
        "yillar": np.array([2020, 2021, 2022, 2023, 2024, 2025]),
        "degerler": np.array([-5.0, -4.0, -1.0, 1.0, 4.0, 5.0]),
        "tip": "sicaklik",
        "alt_sinir": -45.0,
        "ust_sinir": 55.0,
        "aciklama": "Ortalamasi 0.0 olan, yuksek r1 (0.5595) iceren TFPW-MK dogrulama ornegi"
    }
}


# ==============================================================================
# 1. DOSYA YÜKLEME DİALOG MODÜLÜ (GOOGLE COLAB + YEREL MASAÜSTÜ UYUMLU)
# ==============================================================================
def dosya_sec_dialog(asama_basligi, aciklama, izinli_uzantilar):
    """Google Colab'da tarayici Dosya Sec butonunu, yerelde tkinter penceresini acar."""
    print("\n" + "=" * 78)
    print(asama_basligi)
    print(aciklama)
    uzanti_str = " veya ".join(izinli_uzantilar)
    print(f"-> Lutfen acilan pencereden {uzanti_str} dosyanizi secin (Atlamak icin Iptal):")
    print("=" * 78)

    if COLAB_ORTAMI:
        try:
            yuklenen = files.upload()
        except Exception as e:
            print(f"[BILGI] Dosya yukleme iptal edildi: {e}")
            return None, None
        if not yuklenen:
            print("-> Dosya secilmedi, bu asama atlandi.")
            return None, None
        dosya_adi = list(yuklenen.keys())[0]
        if not any(dosya_adi.lower().endswith(ext) for ext in izinli_uzantilar):
            print(f"[HATA] Beklenen uzanti '{uzanti_str}', ancak '{dosya_adi}' yuklendi. Atlandi.")
            return None, None
        print(f"[OK] Dosya basariyla alindi: {dosya_adi}")
        return dosya_adi, io.BytesIO(yuklenen[dosya_adi])
    else:
        try:
            import tkinter as tk
            from tkinter import filedialog
            root = tk.Tk()
            root.withdraw()
            root.attributes("-topmost", True)
            filtre = [(f"Dosyalar ({uzanti_str})", " ".join(f"*{e}" for e in izinli_uzantilar)), ("Tum Dosyalar", "*.*")]
            yol = filedialog.askopenfilename(title=asama_basligi, filetypes=filtre)
            root.destroy()
            if not yol:
                print("-> Dosya secilmedi, bu asama atlandi.")
                return None, None
            print(f"[OK] Dosya secildi: {os.path.basename(yol)}")
            return os.path.basename(yol), yol
        except Exception:
            yol = input(f"Dosya yolunu girin ({uzanti_str}) [Atlamak icin Enter]: ").strip()
            if yol and os.path.exists(yol):
                return os.path.basename(yol), yol
            return None, None


# ==============================================================================
# 2. İSTATİSTİKSEL TESTLER (4'LÜ WIJNGAARD + PETTITT UYGULAMA + TFPW + MK)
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
    return (p < alpha), round(K, 2), round(float(p), 4), int(yillar[idx]), r.tolist(), [round(float(val), 2) for val in u]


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
    pet_kir, pet_k, pet_p, pet_yil, pet_r, pet_u = pettitt_testi(yillar, x, alpha)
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
        "pet_r": pet_r, "pet_u": pet_u,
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
    n_once = int(np.sum(once))
    n_sonra = int(np.sum(sonra))

    if n_once < 3 or n_sonra < 3:
        return x, None, "Kirilma oncesi/sonrasi yetersiz yil (< 3), duzeltme uygulanmadi."

    ort_once = float(np.mean(x[once]))
    ort_sonra = float(np.mean(x[sonra]))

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

    detay_sozluk = {
        "Kirilma_Yili": kirilma_yili,
        "Once_Yil_Sayisi": n_once,
        "Sonra_Yil_Sayisi": n_sonra,
        "Once_Ortalama": round(ort_once, 3),
        "Sonra_Ortalama": round(ort_sonra, 3),
        "Formul": formul_metni,
        "Kisa_Faktor": kisa_faktor,
        "Yillar": yillar.copy(),
        "Ham_Degerler": x.copy(),
        "Homojen_Degerler": x_yeni.copy()
    }
    return x_yeni, detay_sozluk, formul_metni


def lag1_otokorelasyon(x):
    """1. dereceden otokorelasyon katsayisi (r1) ve %95 guven sinirlari."""
    n = len(x)
    xm = np.mean(x)
    pay = float(np.sum((x[:-1] - xm) * (x[1:] - xm)))
    payda = float(np.sum((x - xm) ** 2))
    r1 = pay / payda if payda != 0 else 0.0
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
    return s, round(float(var_s), 4), round(float(z), 4), round(p, 4)


def seriyi_adim_adim_incele(
    seri_adi, yillar, x, tip="yagis", trend_arindir_hom=False,
    hom_kayit_listesi=None, min_yil_esik=30, zorla_homojenlestir=False, zorla_tfpw=False
):
    """
    Tum asamalari (QA/QC -> 4'lu Homojenlik -> Homojenlestirme -> Lag-1 -> TFPW -> MK)
    detayli aciklamalarla calistirir. Mini test modunda zorunlu dal secenekleriyle
    tum mekanizmalarin el hesabiyla karsilastirilmasini saglar.
    """
    print("\n" + "-" * 78)
    print(f"SERİ İNCELEMESİ: {seri_adi}")
    print("-" * 78)

    mask = ~np.isnan(x)
    y = np.asarray(yillar)[mask]
    v = np.asarray(x, dtype=float)[mask]

    # ASAMA 1: WMO VERİ UZUNLUĞU KONTROLÜ
    print(f"[Asama 1 - QA/QC Veri Kontrolu] Periyot: {int(y.min())}-{int(y.max())} | Gecerli Yil Sayisi (N): {len(y)}")
    if len(y) < min_yil_esik:
        print(f"  -> KARAR: RED (Minimum {min_yil_esik} yillik veri sarti saglanamadi).")
        return None
    print(f"  -> KARAR: KABUL (N={len(y)} >= {min_yil_esik} sarti saglandi). Seri: {v.tolist()}")

    # ASAMA 2: WIJNGAARD VD. (2003) 4'LÜ HOMOJENLİK TESTİ DETAYLI RAPORU
    if trend_arindir_hom:
        b_tr = sens_slope(y, v)
        v_test = v - b_tr * (y - y[0])
        print("[Asama 2 - 4'lu Homojenlik Testi (Wijngaard vd., 2003)]")
        print(f"  Not: Sicaklik verisindeki dogal isinma egimi ({b_tr:+.4f} °C/yil) gecici cikarilarak kalintilar test edildi.")
    else:
        v_test = v
        print("[Asama 2 - 4'lu Homojenlik Testi (Wijngaard vd., 2003)] (alpha = 0.01)")

    h = dortlu_homojenlik_degerlendir(y, v_test, alpha=0.01)
    print(f"  1) Pettitt Testi      : Siralar={h['pet_r']} | U_k={h['pet_u']}")
    print(f"                          K = {h['pet_k']} | p = {h['pet_p']} | Aday Yil = {h['pet_yil']} -> {'KIRILMA VAR' if h['pet_kir'] else 'Homojen'}")
    print(f"  2) SNHT Testi         : T = {h['snh_t']} | p = {h['snh_p']} | Aday Yil = {h['snh_yil']} -> {'KIRILMA VAR' if h['snh_kir'] else 'Homojen'}")
    print(f"  3) Buishand Range     : R = {h['bui_r']} | p = {h['bui_p']} | Aday Yil = {h['bui_yil']} -> {'KIRILMA VAR' if h['bui_kir'] else 'Homojen'}")
    print(f"  4) Von Neumann Orani  : N = {h['von_n']} | p = {h['von_p']} -> {'KIRILMA VAR' if h['von_kir'] else 'Homojen'}")
    print(f"  -> Wijngaard 4'lu Degerlendirme: {h['kirilma_sayisi']}/4 testte kirilma -> Sinif: {h['sinif']}")

    # ASAMA 3: UYGULAMA KARARI (PETTITT BAZLI VEYA MİNİ TEST ZORUNLU MOD)
    print("[Asama 3 - Uygulama Karari ve Tek Istasyon Homojenlestirme (Pettitt Bazli)]")
    if h["pet_kir"] or zorla_homojenlestir:
        k_yil = h["pet_yil"]
        neden = f"p ({h['pet_p']}) < 0.01" if h["pet_kir"] else "Mini Test (El Hesabi Dogrulama Modu)"
        print(f"  -> ({neden}) nedeniyle {k_yil} yili kirilma noktasi secilerek duzeltme uygulaniyor:")
        v_duz, detay_sozluk, formul_aciklama = tek_istasyon_homojenlestir(y, v, k_yil, tip=tip)
        if detay_sozluk is not None:
            print(f"     Donemler: {k_yil} oncesi ({detay_sozluk['Once_Yil_Sayisi']} yil, Ort={detay_sozluk['Once_Ortalama']}) | "
                  f"{k_yil} sonrasi ({detay_sozluk['Sonra_Yil_Sayisi']} yil, Ort={detay_sozluk['Sonra_Ortalama']})")
            print(f"     Hesap   : {formul_aciklama}")
            print(f"     Ham Seri      : {np.round(v, 4).tolist()}")
            print(f"     Homojen Seri  : {np.round(v_duz, 4).tolist()}")
            v = v_duz
            uygulama_notu = f"Pettitt Kirilma ({k_yil}) -> {detay_sozluk['Kisa_Faktor']}"
            if hom_kayit_listesi is not None:
                detay_sozluk["Seri"] = seri_adi
                hom_kayit_listesi.append(detay_sozluk)
        else:
            uygulama_notu = formul_aciklama
    else:
        print(f"  -> Pettitt testi p ({h['pet_p']}) >= 0.01 (Homojen) oldugu icin duzeltme yapilmadan mevcut veriyle devam edildi.")
        uygulama_notu = f"Pettitt Homojen (p={h['pet_p']}) - Duzeltme Yok"

    # ASAMA 4: OTOKORELASYON (LAG-1) VE KOŞULLU TFPW (YUE VD., 2002)
    r1, alt_s, ust_s, otokor_var = lag1_otokorelasyon(v)
    print(f"[Asama 4 - Lag-1 Otokorelasyon & TFPW] r1 = {r1} | %95 Guven Araligi: [{alt_s}, {ust_s}]")

    t_float = np.asarray(y, dtype=float)
    if otokor_var or zorla_tfpw:
        neden_tfpw = "r1 guven araligi disinda" if otokor_var else "Mini Test (TFPW El Hesabi Dogrulama Modu)"
        beta0 = sens_slope(t_float, v)
        # El hesabindaki t=1..N indekslemesiyle birebir ayni kalinti degerlerini gostermek icin:
        t_indis = np.arange(1, len(v) + 1, dtype=float)
        y_detrend = v - beta0 * t_indis
        r1_d, _, _, _ = lag1_otokorelasyon(y_detrend)
        v_final = (y_detrend[1:] - r1_d * y_detrend[:-1]) + beta0 * t_indis[1:]
        t_final = t_indis[1:]
        mk_yontem = "TFPW + MK"
        print(f"  -> KARAR: TFPW uygulandi ({neden_tfpw}):")
        print(f"     1) Ilk Sen egimi (beta0) = {beta0:.4f}")
        print(f"     2) Trendden arindirilmis Y_t = {np.round(y_detrend, 4).tolist()} | Kalinti r1* = {r1_d}")
        print(f"     3) On-beyazlatma + Trend geri ekleme (Yeni N={len(v_final)}): {np.round(v_final, 4).tolist()}")
    else:
        v_final = v
        t_final = np.arange(1, len(v) + 1, dtype=float)
        mk_yontem = "Klasik MK"
        print("  -> KARAR: Anlamli otokorelasyon YOK. Seri bozulmadan Klasik MK'ye aktarildi.")

    # ASAMA 5: MANN-KENDALL TREND TESTİ VE SEN'S SLOPE
    s_ist, var_s, z_skor, p_mk = mann_kendall_hesapla(v_final)
    beta_son = round(sens_slope(t_final, v_final), 4)
    birim = "mm/yil" if tip == "yagis" else "°C/yil"
    sonuc_karar = ("Artan Trend (Anlamli)" if z_skor > 0 else "Azalan Trend (Anlamli)") if p_mk < 0.05 else "Trend Yok (p >= 0.05)"

    print(f"[Asama 5 - Mann-Kendall & Sen's Slope] S = {s_ist} | Var(S) = {var_s} | Z = {z_skor} | p = {p_mk}")
    print(f"  -> Sen's Slope = {beta_son:+.4f} {birim} | Nihai Karar (alpha = 0.05): {sonuc_karar}")

    return {
        "Seri": seri_adi,
        "N": len(y),
        "Pettitt_p": h["pet_p"],
        "SNHT_p": h["snh_p"],
        "Buishand_p": h["bui_p"],
        "VonNeumann_p": h["von_p"],
        "Wijngaard_Sinif": f"{h['kirilma_sayisi']}/4 - {h['sinif']}",
        "Uygulama": uygulama_notu,
        "Lag1_r1": r1,
        "MK_Yontem": mk_yontem,
        "MK_S": s_ist,
        "Var_S": var_s,
        "MK_Z": z_skor,
        "MK_p": p_mk,
        "Sens_Slope": beta_son,
        "Sonuc": sonuc_karar
    }


# ==============================================================================
# 3. MİNİ SERİ TEST MODU (HAZIR 6 ELEMANLI SETLERLE EL HESABI DOĞRULAMA)
# ==============================================================================
def mini_seri_testi():
    """
    Kod icindeki 6 elemanli hazir veri setlerini calistirir:
    - Hem ham (dokunulmamis) halleriyle standart istatistiksel karari gosterir,
    - Hem de el hesabiyla karsilastirabilmeniz icin Set 1'de Homojenizasyon,
      Set 2'de TFPW adimlarini zorunlu calistirarak sonuclari yan yana sunar.
    """
    print("\n" + "#" * 78)
    print("MİNİ SERİ DOĞRULAMA MODU (N = 6, EL HESABI KARŞILAŞTIRMA)")
    print("#" * 78)

    sonuclar = []

    # 1. SET 1: [2, 2, 2, 6, 7, 5]
    s1 = HAZIR_MINI_SETLER["set1_standart_sureli_max_yagis"]
    x1_temiz = s1["degerler"][(s1["degerler"] >= s1["alt_sinir"]) & (s1["degerler"] <= s1["ust_sinir"])]

    # 1A) Ham seri uzerinden standart akis (Homojenizasyon olmadan -> Klasik MK)
    sonuclar.append(seriyi_adim_adim_incele(
        seri_adi="Set 1 (HAM - Duzeltmesiz) [2,2,2,6,7,5]",
        yillar=s1["yillar"], x=x1_temiz, tip=s1["tip"],
        trend_arindir_hom=False, min_yil_esik=5,
        zorla_homojenlestir=False, zorla_tfpw=False
    ))

    # 1B) Oransal Homojenizasyon (k=3.0) uygulanmis haliyle akis
    sonuclar.append(seriyi_adim_adim_incele(
        seri_adi="Set 1 (HOMOJENIZE k=3.0) [6,6,6,6,7,5]",
        yillar=s1["yillar"], x=x1_temiz, tip=s1["tip"],
        trend_arindir_hom=False, min_yil_esik=5,
        zorla_homojenlestir=True, zorla_tfpw=False
    ))

    # 2. SET 2: [-5, -4, -1, 1, 4, 5]
    s2 = HAZIR_MINI_SETLER["set2_gunluk_veri_maksimum_sicakliklar"]
    x2_temiz = s2["degerler"][(s2["degerler"] >= s2["alt_sinir"]) & (s2["degerler"] <= s2["ust_sinir"])]

    # 2A) Ham seri uzerinden Klasik MK (TFPW olmadan)
    sonuclar.append(seriyi_adim_adim_incele(
        seri_adi="Set 2 (HAM - Klasik MK) [-5,-4,-1,1,4,5]",
        yillar=s2["yillar"], x=x2_temiz, tip=s2["tip"],
        trend_arindir_hom=False, min_yil_esik=5,
        zorla_homojenlestir=False, zorla_tfpw=False
    ))

    # 2B) TFPW (Yue vd., 2002) uygulanmis haliyle TFPW + MK
    sonuclar.append(seriyi_adim_adim_incele(
        seri_adi="Set 2 (TFPW + MK) [-4,-1,1,4,5]",
        yillar=s2["yillar"], x=x2_temiz, tip=s2["tip"],
        trend_arindir_hom=False, min_yil_esik=5,
        zorla_homojenlestir=False, zorla_tfpw=True
    ))

    df_mini = pd.DataFrame([s for s in sonuclar if s is not None])
    pd.set_option("display.max_columns", None)
    pd.set_option("display.width", 1400)
    print("\n" + "=" * 78)
    print("MİNİ SERİ TESTİ KARŞILAŞTIRMALI ÖZET TABLOSU (EL HESABI TEYİDİ)")
    print("=" * 78)
    print(df_mini.to_string(index=False))


# ==============================================================================
# 4. GERÇEK MGM DOSYALARI İLE ÇALIŞMA MODU
# ==============================================================================
def gercek_veri_calistir():
    sonuclar = []
    hom_kayitlari = []

    txt_ad, txt_icerik = dosya_sec_dialog(
        asama_basligi="BOLUM 1/2: Gunluk Sicaklik veya Yagis (.txt) Dosyasini Secin",
        aciklama="Beklenen Format: Istasyon_No | Istasyon_Adi | YIL | AY | GUN | DEGER",
        izinli_uzantilar=[".txt"]
    )

    if txt_icerik is not None:
        try:
            df_t = pd.read_csv(txt_icerik, sep="|", encoding="utf-8")
        except UnicodeDecodeError:
            if hasattr(txt_icerik, "seek"):
                txt_icerik.seek(0)
            df_t = pd.read_csv(txt_icerik, sep="|", encoding="cp1254")

        df_t.columns = [str(c).strip() for c in df_t.columns]
        deger_kol = df_t.columns[-1]
        df_t["YIL"] = pd.to_numeric(df_t["YIL"], errors="coerce")
        df_t["AY"] = pd.to_numeric(df_t["AY"], errors="coerce")
        df_t["DEGER"] = pd.to_numeric(df_t[deger_kol].astype(str).str.replace(",", "."), errors="coerce")
        df_t = df_t.dropna(subset=["YIL", "AY"]).copy()
        df_t["YIL"] = df_t["YIL"].astype(int)
        df_t["AY"] = df_t["AY"].astype(int)
        df_t = df_t[df_t["YIL"] <= 2025].copy()

        if "Istasyon_No" in df_t.columns and "Istasyon_Adi" in df_t.columns:
            df_t["Istasyon_Etiket"] = df_t["Istasyon_No"].astype(str).str.strip() + " - " + df_t["Istasyon_Adi"].astype(str).str.strip()
        elif "Istasyon_Adi" in df_t.columns:
            df_t["Istasyon_Etiket"] = df_t["Istasyon_Adi"].astype(str).str.strip()
        else:
            df_t["Istasyon_Etiket"] = "Istasyon"

        is_yagis = ("yagis" in deger_kol.lower()) or ("yağış" in deger_kol.lower())
        for ist_adi, grup in df_t.groupby("Istasyon_Etiket"):
            grup = grup.copy()
            if is_yagis:
                grup["DEGER"] = grup["DEGER"].fillna(0.0)
                grup.loc[(grup["DEGER"] < 0) | (grup["DEGER"] > 500), "DEGER"] = np.nan
                gecerli_yillar = grup.groupby("YIL")["DEGER"].count()
                grup_temiz = grup[grup["YIL"].isin(gecerli_yillar[gecerli_yillar >= 1].index)]
                yillik_top = grup_temiz.groupby("YIL")["DEGER"].sum().reset_index()
                yillik_mak = grup_temiz.groupby("YIL")["DEGER"].max().reset_index()
                sonuclar.append(seriyi_adim_adim_incele(f"{ist_adi} | Yillik Toplam Yagis (mm)", yillik_top["YIL"], yillik_top["DEGER"], tip="yagis", trend_arindir_hom=False, hom_kayit_listesi=hom_kayitlari))
                sonuclar.append(seriyi_adim_adim_incele(f"{ist_adi} | Gunluk Maks. Yagis (mm)", yillik_mak["YIL"], yillik_mak["DEGER"], tip="yagis", trend_arindir_hom=False, hom_kayit_listesi=hom_kayitlari))
            else:
                grup.loc[(grup["DEGER"] < -45) | (grup["DEGER"] > 55), "DEGER"] = np.nan
                aylik_eksik = grup.groupby(["YIL", "AY"])["DEGER"].apply(lambda s: s.isna().sum())
                for (y_i, m_i) in aylik_eksik[aylik_eksik > 5].index:
                    grup.loc[(grup["YIL"] == y_i) & (grup["AY"] == m_i), "DEGER"] = np.nan
                gecerli_yillar = grup.groupby("YIL")["DEGER"].count()
                grup_temiz = grup[grup["YIL"].isin(gecerli_yillar[gecerli_yillar >= 330].index)]
                yillik_ort = grup_temiz.groupby("YIL")["DEGER"].mean().reset_index()
                yillik_mak = grup_temiz.groupby("YIL")["DEGER"].max().reset_index()
                sonuclar.append(seriyi_adim_adim_incele(f"{ist_adi} | Yillik Ort. {deger_kol}", yillik_ort["YIL"], yillik_ort["DEGER"], tip="sicaklik", trend_arindir_hom=True, hom_kayit_listesi=hom_kayitlari))
                sonuclar.append(seriyi_adim_adim_incele(f"{ist_adi} | Yillik Maks. {deger_kol}", yillik_mak["YIL"], yillik_mak["DEGER"], tip="sicaklik", trend_arindir_hom=True, hom_kayit_listesi=hom_kayitlari))

    std_ad, std_icerik = dosya_sec_dialog(
        asama_basligi="BOLUM 2/2: Standart Sureli Maksimum Yagis (.xlsx / .csv) Dosyasini Secin",
        aciklama="Beklenen Format: MGM TABLO sayfasi (5dk - 24sa standart sureli maksimum yagislar)",
        izinli_uzantilar=[".xlsx", ".csv"]
    )

    if std_icerik is not None:
        try:
            df_x = pd.read_excel(std_icerik, sheet_name="TABLO", header=None) if std_ad.lower().endswith(".xlsx") else pd.read_csv(std_icerik, header=None)
            ist_std = str(df_x.iloc[1, 0]).replace("METEOROLOJİ İSTASYONU", "").strip()
            sureler = ["5dk", "10dk", "15dk", "30dk", "1sa", "2sa", "3sa", "4sa", "5sa", "6sa", "8sa", "12sa", "18sa", "24sa"]
            satirlar = []
            for i in range(5, len(df_x)):
                try:
                    yil = int(float(df_x.iloc[i, 0]))
                    if 1900 <= yil <= 2025:
                        satirlar.append([yil] + list(pd.to_numeric(df_x.iloc[i, 1:15], errors="coerce").values))
                except (ValueError, TypeError):
                    break
            df_std = pd.DataFrame(satirlar, columns=["Yil"] + sureler).sort_values("Yil").reset_index(drop=True)
            for s in sureler:
                sonuclar.append(seriyi_adim_adim_incele(f"{ist_std} | Standart {s} (mm)", df_std["Yil"], df_std[s], tip="yagis", trend_arindir_hom=False, hom_kayit_listesi=hom_kayitlari))
        except Exception as e:
            print(f"[HATA] Standart sureli dosya okunamadi: {e}")

    sonuclar = [s for s in sonuclar if s is not None]
    if sonuclar:
        df_sonuc = pd.DataFrame(sonuclar)
        pd.set_option("display.max_columns", None)
        pd.set_option("display.width", 1400)
        print("\n" + "=" * 78)
        print("NIHAI OZET TABLO")
        print("=" * 78)
        print(df_sonuc.to_string(index=False))


def main():
    print("=" * 78)
    print("HIDROKLIMATOLOJIK ZAMAN SERISI ANALIZ ARACI (pamukkaleyl.py)")
    print("  [1] Mini Seri Testi (Kod icindeki 6 elemanli hazir setlerle el hesabi teyidi)")
    print("  [2] Gercek MGM Verileri (Dosya secme penceresi ile .txt / .xlsx yukle)")
    print("=" * 78)
    secim = input("Calistirma modunu secin (1 veya 2) [Varsayilan 1]: ").strip()
    if secim == "2":
        gercek_veri_calistir()
    else:
        mini_seri_testi()


if __name__ == "__main__":
    main()
