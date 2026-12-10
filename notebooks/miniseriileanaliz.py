import numpy as np
from scipy import stats

# ==============================================================================
# 1. AKILDA KALICI MİNİMUM VERİ SETLERİ (-9 ile +9 arası, N = 6)
# ==============================================================================
set1_standart_sureli_max_yagis = np.array([2.0, 2.0, 2.0, 6.0, 7.0, 5.0])
set2_gunluk_veri_maksimum_sicakliklar = np.array([-5.0, -4.0, -1.0, 1.0, 4.0, 5.0])

# ==============================================================================
# 2. TEMEL FONKSİYONLAR (QA/QC -> PETTITT -> HOMOJENİZASYON -> LAG-1 -> TFPW -> MK)
# ==============================================================================
def qaqc_kontrol(x, alt_sinir, ust_sinir):
    """Fiziksel sinir disindaki degerleri eler."""
    temiz = x[(x >= alt_sinir) & (x <= ust_sinir)]
    return temiz

def pettitt_hesapla(x):
    """Non-parametrik Pettitt testi (Sira -> U_k -> K -> p)."""
    n = len(x)
    siralar = stats.rankdata(x)
    u_listesi = [2 * np.sum(siralar[:k]) - k * (n + 1) for k in range(1, n)]
    abs_u = np.abs(u_listesi)
    idx = int(np.argmax(abs_u))
    K = float(abs_u[idx])
    p = min(2.0 * np.exp((-6.0 * (K ** 2)) / (n ** 3 + n ** 2)), 1.0)
    return siralar, u_listesi, K, round(float(p), 4), idx + 1

def homojenize_et(x, kirilma_noktasi, tip="yagis"):
    """Kirilma oncesini, kirilma sonrasi donem ortalamasina esitler."""
    ort_once = float(np.mean(x[:kirilma_noktasi]))
    ort_sonra = float(np.mean(x[kirilma_noktasi:]))
    if tip == "yagis":
        k_orani = ort_sonra / ort_once
        x_yeni = np.concatenate([x[:kirilma_noktasi] * k_orani, x[kirilma_noktasi:]])
        islem = f"k = {ort_sonra} / {ort_once} = {k_orani:.2f} (Ilk {kirilma_noktasi} veri carpildi)"
    else:
        dt_fark = ort_sonra - ort_once
        x_yeni = np.concatenate([x[:kirilma_noktasi] + dt_fark, x[kirilma_noktasi:]])
        islem = f"dT = {ort_sonra} - {ort_once} = {dt_fark:+.2f} (Ilk {kirilma_noktasi} veriye eklendi)"
    return x_yeni, islem

def lag1_hesapla(x):
    """1. dereceden otokorelasyon (r1) hesabi."""
    xm = np.mean(x)
    r1 = np.sum((x[:-1] - xm) * (x[1:] - xm)) / np.sum((x - xm) ** 2)
    return round(float(r1), 4)

def sens_slope_hesapla(x):
    """Ikili egimlerin medyani (Sen's Slope)."""
    n = len(x)
    egimler = [(x[j] - x[i]) / (j - i) for i in range(n) for j in range(i + 1, n)]
    return float(np.median(egimler))

def mk_hesapla(x):
    """Mann-Kendall S, Var(S), Z ve cift yonlu p-degeri."""
    n = len(x)
    s = sum(int(np.sign(x[j] - x[i])) for i in range(n - 1) for j in range(i + 1, n))
    _, sayimlar = np.unique(x, return_counts=True)
    baglar = sayimlar[sayimlar > 1]
    var_s = (n * (n - 1) * (2 * n + 5) - np.sum(baglar * (baglar - 1) * (2 * baglar + 5))) / 18.0
    z = (s - 1) / np.sqrt(var_s) if s > 0 else ((s + 1) / np.sqrt(var_s) if s < 0 else 0.0)
    p = 2 * (1 - stats.norm.cdf(abs(z)))
    return s, round(float(var_s), 4), round(float(z), 4), round(float(p), 4)

def tam_akis_calistir(ad, ham_veri, tip, alt_s, ust_s, k_esik=9.0, r1_esik=0.50):
    print("\n" + "=" * 72)
    print(f"VERİ SETİ: {ad} -> {ham_veri.tolist()}")
    print("=" * 72)

    # 1. QA/QC
    x = qaqc_kontrol(ham_veri, alt_s, ust_s)
    print(f"1) QA/QC          : Sinir [{alt_s}, {ust_s}] -> Gecerli N = {len(x)} -> {x.tolist()}")

    # 2. Homojenlik (Pettitt)
    siralar, u_list, K, p_pet, k_nokta = pettitt_hesapla(x)
    print(f"2) Pettitt Testi  : Siralar={siralar.tolist()} | U_k={u_list} | K={K} (t={k_nokta}), p={p_pet}")

    # 3. Homojenizasyon (Ornek mekanizmayi gormek icin K >= 9 ve sicrama varsa uygula)
    if K >= k_esik and np.std(np.diff(x)) > 1.2:
        x, aciklama = homojenize_et(x, k_nokta, tip=tip)
        print(f"3) Homojenizasyon : UYGULANDI -> {aciklama}")
        print(f"                    Yeni Seri = {x.tolist()}")
    else:
        print("3) Homojenizasyon : GEREKMEDI (Seri tekil sicrama icermiyor)")

    # 4. Lag-1 Otokorelasyon ve TFPW
    r1 = lag1_hesapla(x)
    print(f"4) Lag-1 (r1)     : r1 = {r1} (Esik: |r1| > {r1_esik})")
    if abs(r1) > r1_esik:
        t = np.arange(1, len(x) + 1, dtype=float)
        b0 = sens_slope_hesapla(x)
        y_detrend = x - b0 * t
        r1_d = lag1_hesapla(y_detrend)
        x_son = (y_detrend[1:] - r1_d * y_detrend[:-1]) + b0 * t[1:]
        print(f"   TFPW Uygulandi : b0={b0}, y_detrend={y_detrend.tolist()}, r1*={r1_d}")
        print(f"                    TFPW Sonrasi Seri (N={len(x_son)}) = {np.round(x_son, 4).tolist()}")
    else:
        x_son = x
        print("   TFPW Atlandi   : Otokorelasyon esik altinda, klasik MK uygulanacak.")

    # 5. Mann-Kendall ve Sen's Slope
    s, var_s, z, p_mk = mk_hesapla(x_son)
    egim = round(sens_slope_hesapla(x_son), 4)
    print(f"5) MK & Sen Slope : S={s}, Var(S)={var_s}, Z={z}, p={p_mk} | Sen's Slope = {egim}")

# İki seti çalıştır
tam_akis_calistir("set1_standart_sureli_max_yagis", set1_standart_sureli_max_yagis, "yagis", 0, 500)
tam_akis_calistir("set2_gunluk_veri_maksimum_sicakliklar", set2_gunluk_veri_maksimum_sicakliklar, "sicaklik", -45, 55)
