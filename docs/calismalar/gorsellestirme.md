# Bölgesel Trend Haritaları ve Uyum Tablosu Görselleştirme

Bu sayfa, **`pamukkaleyl.py`** analiz hattından üretilen **`QAQC_4luHomojenlik_Pettitt_MK_ITA_Raporu.xlsx`** çıktısı ile istasyon koordinat dosyasını (`202611111B60_Beni_Oku!!!.txt`) birleştirerek tez sunumuna hazır **özet uyum tablosu** ve **Marmara Bölgesi trend haritalarını** otomatik olarak üretir.

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/mkoztas/mkoztas.github.io/blob/main/docs/notebooks/harita_gorsellestirme.ipynb)

---

## Üretilen Çıktılar

| Dosya Adı | İçerik |
| :--- | :--- |
| `Tez_Ozet_Uyum_Tablosu.xlsx` | Her istasyon için `↑ Artan`, `— Yok`, `↓ Azalan` süre sayıları, anlamlı trend görülen süreler ve üç yöntemin (MK, ITA, Sen's Slope) uyum oranı |
| `Sekil_Ozet_Harita_MK.png` | Artan süre sayısına göre boyutlanan üçgen sembollerle istasyon bazlı genel özet haritası (300 DPI) |
| `Sekil_3lu_Karsilastirma_18sa.png` | Seçili süre (`18sa`) için yan yana **(a) Mann–Kendall**, **(b) Şen ITA**, **(c) Sen's Slope** karşılaştırma haritası (300 DPI) |
| `Sekil_3lu_Karsilastirma_24sa.png` | Seçili süre (`24sa`) için yan yana 3'lü yöntem karşılaştırma haritası (300 DPI) |

---

## Google Colab'da Nasıl Çalıştırılır?

1. Yukarıdaki **Open in Colab** rozetine tıklayın.
2. Sol taraftaki **Dosyalar (`📁`)** paneline şu iki dosyayı sürükleyip bırakın:
   - `QAQC_4luHomojenlik_Pettitt_MK_ITA_Raporu.xlsx`
   - `202611111B60_Beni_Oku!!!.txt`
3. Çalışma defterindeki hücreyi çalıştırın. `cartopy` paketi otomatik kurulur, grafikler hücre altında görüntülenir ve tüm çıktılar çalışma dizinine kaydedilir.

---

## Kaynak Kod

* Python Betiği: [`docs/notebooks/harita_gorsellestirme.py`](https://raw.githubusercontent.com/mkoztas/mkoztas.github.io/main/docs/notebooks/harita_gorsellestirme.py)
* Colab Defteri: [`docs/notebooks/harita_gorsellestirme.ipynb`](https://github.com/mkoztas/mkoztas.github.io/blob/main/docs/notebooks/harita_gorsellestirme.ipynb)
