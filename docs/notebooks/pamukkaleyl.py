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

# Konsol renk kodlari (Google Colab ve standart terminallerde calisir)
KIRMIZI = "\033[91m"
YESIL = "\033[92m"
KALIN = "\033[1m"
SIFIRLA = "\033[0m"

# Tum ara hesap adimlarini TXT gunlugune biriktirmek icin global liste
GUNLUK_SATIRLARI = []


def gunluk_yaz(metin="", renkli_ekran=None):
    """Hem konsola basar hem de temiz (renk kodsuz) metni TXT hesap gunlugune ekler."""
    if renkli_ekran is not None:
        print(renkli_ekran)
    else:
        print(metin)
    GUNLUK_SATIRLARI.append(str(metin))


def kirmizi_uyari(metin):
    """Standart disi durumlari konsolda kirmizi vurgular, gunluge temiz yazar."""
    gunluk_yaz(metin, renkli_ekran=f"{KIRMIZI}{KALIN}{metin}{SIFIRLA}")


# ==============================================================================
# 1. ÇOKLU DOSYA YÜKLEME DİALOG MODÜLÜ (1 - 30+ İSTASYON DESTEKLİ)
# ==============================================================================
def coklu_dosya_sec_dialog(asama_basligi, aciklama, izinli_uzantilar):
    """Google Colab'da veya yerelde tek/coklu dosya secimine izin verir."""
    print("\n" + "=" * 78)
    print(asama_basligi)
    print(aciklama)
    uzanti_str = " veya ".join(izinli_uzantilar)
    print(f"-> Lutfen acilan pencereden {uzanti_str} dosyanizi/dosyalarinizi secin (Atlamak icin Iptal):")
    print("=" * 78)

    secilenler = []
    if COLAB_ORTAMI:
        try:
            yuklenen = files.upload()
        except Exception as e:
            print(f"[BILGI] Dosya yukleme iptal edildi: {e}")
            return []
        if not yuklenen:
            print("-> Dosya secilmedi, bu asama atlandi.")
            return []
        for dosya_adi, icerik in yuklenen.items():
            if any(dosya_adi.lower().endswith(ext) for ext in izinli_uzantilar):
                print(f"{YESIL}[OK] Dosya alindi: {dosya_adi}{SIFIRLA}")
                secilenler.append((dosya_adi, io.BytesIO(icerik)))
            else:
                kirmizi_uyari(f"[HATA] Desteklenmeyen uzanti atlandi: {dosya_adi}")
        return secilenler
    else:
        try:
            import tkinter as tk
            from tkinter import filedialog
            root = tk.Tk()
            root.withdraw()
            root.attributes("-topmost", True)
            filtre = [(f"Dosyalar ({uzanti_str})", " ".join(f"*{e}" for e in izinli_uzantilar)), ("Tum Dosyalar", "*.*")]
            yollar = filedialog.askopenfilenames(title=asama_basligi, filetypes=filtre)
            root.destroy()
            if not yollar:
                print("-> Dosya secilmedi, bu asama atlandi.")
                return []
            for yol in yollar:
                print(f"{YESIL}[OK] Dosya secildi: {os.path.basename(yol)}{SIFIRLA}")
                secilenler.append((os.path.basename(yol), yol))
            return secilenler
        except Exception:
            yol = input(f"Dosya yolunu girin ({uzanti_str}) [Atlamak icin Enter]: ").strip()
            if yol and os.path.exists(yol):
                return [(os.path.basename(yol), yol)]
            return []


# ==============================================================================
# 2. İSTATİSTİKSEL TESTLER (4'LÜ WIJNGAARD + PETTITT + TFPW + MK + ITA)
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
    """2. Test: Standart Normal Homojenlik Testi (SNHT)."""
    n = len(x)
    std_val = np.std(x, ddof=1)
    if std_val == 0:
        return False, 0.0, 1.0, int(yillar[0])
    z = (x - np.mean(x)) / std_val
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
    """3. Test: Buishand Araligi (Range) Testi."""
    n = len(x)
    s_std = np.std(x, ddof=1)
    if s_std == 0:
        return False, 0.0, 1.0, int(yillar[0])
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
    """4. Test: Von Neumann Orani Testi."""
    n = len(x)
    num = np.sum(np.diff(x) ** 2)
    den = np.sum((x - np.mean(x)) ** 2)
    if den == 0:
        return False, 2.0, 0.5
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
        faktor_deger = round(float(k_katsayi), 6)
        islem_turu = "CARP"
    else:
        dt_fark = ort_sonra - ort_once
        x_yeni = np.where(once, x + dt_fark, x)
        formul_metni = f"Fark Esitleme: dT = Ort_Sonra ({ort_sonra:.2f}) - Ort_Once ({ort_once:.2f}) = {dt_fark:+.3f} °C"
        kisa_faktor = f"dT={dt_fark:+.3f}"
        faktor_deger = round(float(dt_fark), 6)
        islem_turu = "TOPLA"

    detay_sozluk = {
        "Kirilma_Yili": kirilma_yili,
        "Once_Yil_Sayisi": n_once,
        "Sonra_Yil_Sayisi": n_sonra,
        "Once_Ortalama": round(ort_once, 3),
        "Sonra_Ortalama": round(ort_sonra, 3),
        "Formul": formul_metni,
        "Kisa_Faktor": kisa_faktor,
        "Faktor_Deger": faktor_deger,
        "Islem_Turu": islem_turu,
        "Yillar": yillar.copy(),
        "Ham_Degerler": x.copy(),
        "Homojen_Degerler": x_yeni.copy()
    }
    return x_yeni, detay_sozluk, formul_metni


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
    return s, round(float(var_s), 4), round(float(z), 4), round(p, 4)


def yenilikci_sen_ita(x):
    """Yenilikci Sen (ITA - Sen 2012, 2017) trend egimi ve %95 guven sinirlari."""
    x = np.asarray(x, dtype=float)
    if len(x) % 2 != 0:
        x = np.delete(x, len(x) // 2)
    n = len(x)
    yarim = n // 2
    x1 = np.sort(x[:yarim])
    x2 = np.sort(x[yarim:])

    s_ita = 2.0 * (np.mean(x2) - np.mean(x1)) / n
    rho = float(np.corrcoef(x1, x2)[0, 1]) if (np.std(x1) > 0 and np.std(x2) > 0) else 0.0
    sigma_s = (2.0 * np.sqrt(2.0) / (n * np.sqrt(n))) * np.std(x, ddof=1) * np.sqrt(max(0.0, 1.0 - rho))
    sinir_95 = 1.96 * sigma_s

    anlamli = abs(s_ita) > sinir_95
    karar = ("Artan Trend (Anlamli)" if s_ita > 0 else "Azalan Trend (Anlamli)") if anlamli else "Trend Yok"
    return round(float(s_ita), 4), round(float(sinir_95), 4), karar


def seriyi_adim_adim_incele(seri_adi, yillar, x, istasyon_adi="", parametre_adi="", tip="yagis", trend_arindir_hom=False, hom_kayit_listesi=None):
    gunluk_yaz("\n" + "-" * 78)
    gunluk_yaz(f"SERİ İNCELEMESİ: {seri_adi}")
    gunluk_yaz("-" * 78)

    mask = ~np.isnan(x)
    y = np.asarray(yillar)[mask]
    v = np.asarray(x, dtype=float)[mask]

    if len(y) < 4:
        kirmizi_uyari(f"[Asama 1 - QA/QC] RED: N={len(y)} (< 4). Istatistiksel hesaplama icin en az 4 yil gerekir.")
        return None

    gunluk_yaz(f"[Asama 1 - QA/QC Veri Kontrolu] Periyot: {int(y.min())}-{int(y.max())} | Gecerli Yil Sayisi (N): {len(y)}")
    if len(y) < 30:
        wmo_durum = "RED (N < 30)"
        kirmizi_uyari(f"  -> [STANDART DISI / RED] WMO-No. 100 (N >= 30) sarti saglanamadi (N={len(y)}). Test amacli devam ediliyor...")
    else:
        wmo_durum = "KABUL"
        gunluk_yaz("  -> KARAR: KABUL (N >= 30 sarti saglandi).", f"  -> {YESIL}KARAR: KABUL (N >= 30 sarti saglandi).{SIFIRLA}")

    if trend_arindir_hom:
        b_tr = sens_slope(y, v)
        v_test = v - b_tr * (y - y[0])
        gunluk_yaz("[Asama 2 - 4'lu Homojenlik Testi (Wijngaard vd., 2003)]")
        gunluk_yaz(f"  Not: Sicaklik verisindeki dogal isinma egimi ({b_tr:+.4f} °C/yil) gecici cikarilarak kalintilar test edildi.")
    else:
        v_test = v
        gunluk_yaz("[Asama 2 - 4'lu Homojenlik Testi (Wijngaard vd., 2003)] (alpha = 0.01)")

    h = dortlu_homojenlik_degerlendir(y, v_test, alpha=0.01)
    if len(y) <= 10:
        gunluk_yaz(f"  * Pettitt Ara Adimlar : Siralar={h['pet_r']} | U_k={h['pet_u']}")
    gunluk_yaz(f"  1) Pettitt Testi      : K = {h['pet_k']} | p = {h['pet_p']} | Aday Yil = {h['pet_yil']} -> {'KIRILMA VAR' if h['pet_kir'] else 'Homojen'}")
    gunluk_yaz(f"  2) SNHT Testi         : T = {h['snh_t']} | p = {h['snh_p']} | Aday Yil = {h['snh_yil']} -> {'KIRILMA VAR' if h['snh_kir'] else 'Homojen'}")
    gunluk_yaz(f"  3) Buishand Range     : R = {h['bui_r']} | p = {h['bui_p']} | Aday Yil = {h['bui_yil']} -> {'KIRILMA VAR' if h['bui_kir'] else 'Homojen'}")
    gunluk_yaz(f"  4) Von Neumann Orani  : N = {h['von_n']} | p = {h['von_p']} -> {'KIRILMA VAR' if h['von_kir'] else 'Homojen'}")

    if h["kirilma_sayisi"] >= 2:
        kirmizi_uyari(f"  -> [STANDART DISI] Wijngaard 4'lu Degerlendirme: {h['kirilma_sayisi']}/4 testte kirilma -> Sinif: {h['sinif']}")
    else:
        gunluk_yaz(f"  -> Wijngaard 4'lu Degerlendirme: {h['kirilma_sayisi']}/4 testte kirilma -> Sinif: {h['sinif']}")

    gunluk_yaz("[Asama 3 - Uygulama Karari ve Tek Istasyon Homojenlestirme (Pettitt Bazli)]")
    if h["pet_kir"]:
        k_yil = h["pet_yil"]
        kirmizi_uyari(f"  -> [STANDART DISI] Pettitt p ({h['pet_p']}) < 0.01: {k_yil} yili baz alinarak duzeltme uygulaniyor:")
        v_duz, detay_sozluk, formul_aciklama = tek_istasyon_homojenlestir(y, v, k_yil, tip=tip)
        if detay_sozluk is not None:
            gunluk_yaz(f"     Donemler: {k_yil} oncesi ({detay_sozluk['Once_Yil_Sayisi']} yil, Ort={detay_sozluk['Once_Ortalama']}) | "
                       f"{k_yil} sonrasi ({detay_sozluk['Sonra_Yil_Sayisi']} yil, Ort={detay_sozluk['Sonra_Ortalama']})")
            gunluk_yaz(f"     Hesap   : {formul_aciklama}")
            v = v_duz
            uygulama_notu = f"Pettitt Kirilma ({k_yil}) -> {detay_sozluk['Kisa_Faktor']}"
            if hom_kayit_listesi is not None:
                detay_sozluk["Seri"] = seri_adi
                hom_kayit_listesi.append(detay_sozluk)
        else:
            uygulama_notu = f"Pettitt Kirilma ({k_yil}) -> {formul_aciklama}"
    else:
        gunluk_yaz(f"  -> Pettitt testi p ({h['pet_p']}) >= 0.01 (Homojen) oldugu icin duzeltme yapilmadan devam edildi.")
        uygulama_notu = f"Pettitt Homojen (p={h['pet_p']}) - Duzeltme Yok"

    r1, alt_s, ust_s, otokor_var = lag1_otokorelasyon(v)
    gunluk_yaz(f"[Asama 4 - Lag-1 Otokorelasyon & TFPW] r1 = {r1} | %95 Guven Araligi: [{alt_s}, {ust_s}]")

    t_float = np.asarray(y, dtype=float)
    if otokor_var:
        beta0 = sens_slope(t_float, v)
        y_detrend = v - beta0 * t_float
        r1_d, _, _, _ = lag1_otokorelasyon(y_detrend)
        v_final = (y_detrend[1:] - r1_d * y_detrend[:-1]) + beta0 * t_float[1:]
        t_final = t_float[1:]
        mk_yontem = "TFPW + MK"
        kirmizi_uyari(f"  -> [OTOKORELASYON VAR] r1 guven araligi disinda. TFPW uygulandi (beta0={beta0:.4f}, r1*={r1_d}).")
    else:
        v_final = v
        t_final = t_float
        mk_yontem = "Klasik MK"
        gunluk_yaz("  -> KARAR: Anlamli otokorelasyon YOK. Seri bozulmadan Klasik MK'ye aktarildi.")

    s_ist, var_s, z_skor, p_mk = mann_kendall_hesapla(v_final)
    beta_son = round(sens_slope(t_final, v_final), 4)
    birim = "mm/yil" if tip == "yagis" else "°C/yil"
    sonuc_karar = ("Artan Trend (Anlamli)" if z_skor > 0 else "Azalan Trend (Anlamli)") if p_mk < 0.05 else "Trend Yok (p >= 0.05)"

    gunluk_yaz(f"[Asama 5 - Mann-Kendall & Sen's Slope] S = {s_ist} | Var(S) = {var_s} | Z = {z_skor} | p = {p_mk}")
    gunluk_yaz(f"  -> Sen's Slope = {beta_son:+.4f} {birim} | Nihai Karar (alpha = 0.05): {sonuc_karar}")

    ita_egim, ita_sinir95, ita_karar = yenilikci_sen_ita(v)
    gunluk_yaz(f"[Asama 6 - Yenilikci Sen (ITA) Trend Analizi] s_ITA = {ita_egim:+.4f} {birim} | %95 Guven Siniri = ±{ita_sinir95:.4f} -> {ita_karar}")

    return {
        "Istasyon": istasyon_adi or seri_adi.split("|")[0].strip(),
        "Parametre": parametre_adi or (seri_adi.split("|")[1].strip() if "|" in seri_adi else seri_adi),
        "Seri": seri_adi,
        "Periyot": f"{int(y.min())}-{int(y.max())}",
        "N_Yil": len(y),
        "WMO": wmo_durum,
        "Pettitt_K": h["pet_k"],
        "Pettitt_p": h["pet_p"],
        "SNHT_p": h["snh_p"],
        "Buishand_p": h["bui_p"],
        "VonNeumann_p": h["von_p"],
        "Wijngaard_Sinif": f"{h['kirilma_sayisi']}/4 - {h['sinif']}",
        "Uygulama_Karari (Pettitt)": uygulama_notu,
        "Lag1_r1": r1,
        "MK_Yontem": mk_yontem,
        "MK_S": s_ist,
        "Var_S": var_s,
        "MK_Z": z_skor,
        "MK_p": p_mk,
        "Sens_Slope": beta_son,
        "MK_Sonuc": sonuc_karar,
        "ITA_Egim": ita_egim,
        "ITA_Sinir_95": ita_sinir95,
        "ITA_Sonuc": ita_karar
    }


# ==============================================================================
# 3. 4 SEKMELİ EXCEL RAPORU VE TXT HESAP GÜNLÜĞÜ OLUŞTURUCU
# ==============================================================================
def raporlari_kaydet(df_sonuc, hom_kayitlari):
    xlsx_adi = "QAQC_4luHomojenlik_Pettitt_MK_ITA_Raporu.xlsx"
    log_adi = "Tum_Istasyonlar_Hesap_Gunlugu.txt"

    # 1. TXT Hesap Gunlugu
    with open
