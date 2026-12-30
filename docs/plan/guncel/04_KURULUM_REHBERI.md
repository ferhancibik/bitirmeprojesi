# KURULUM REHBERİ

## Paketi GitHub'a yükleme ve projeyi çalıştırma

**Kime:** Ferhan · **Tarih:** 30 Aralık 2026 · **Sistem:** Windows, PowerShell

> Acelen varsa yalnız **Bölüm 1 ve 2** yeterli: işler GitHub'a yüklenir. Bölüm 3 ve sonrası projeyi kendi bilgisayarında çalıştırmak içindir.

| Zip'in içindeki dosya | Ne işe yarar |
|---|---|
| `KURULUM_REHBERI.pdf` | Bu belge |
| `bitirme.bundle` | Yeni dal, bütün commit geçmişiyle |
| `yolo11n_visdrone_v3.pt` | Eğitilmiş model (git'e konmaz) |

---

# 1. HAZIRLIK

1. Zip'i bir klasöre çıkar.
2. Git kurulu değilse `git-scm.com` adresinden kur.
3. Bilgisayarında `bitirmeprojesi` klasörü yoksa projeyi indir:

```
git clone https://github.com/ferhancibik/bitirmeprojesi.git
```

4. `bitirme.bundle` dosyasını `bitirmeprojesi` klasörünün **içine** kopyala.
5. O klasörü Dosya Gezgini'nde aç, adres çubuğuna `powershell` yazıp Enter'a bas. Bundan sonraki bütün komutlar bu pencerede çalışır.

---

# 2. GITHUB'A YÜKLEME

### 2.1 Yeni dalı al

```
git fetch ./bitirme.bundle sistem/guvenilirlik-katmani:sistem/guvenilirlik-katmani
```

### 2.2 Yükle

```
git push -u origin sistem/guvenilirlik-katmani
```

GitHub giriş penceresi açılırsa **kendi hesabınla** gir.

### 2.3 Kontrol et

GitHub'da depoyu aç, dal listesinde `sistem/guvenilirlik-katmani` görünmeli. Güncel raporlar o dalda, `docs/plan/pdf/` klasöründe.

> `master` dalı **değişmez**. Yeni işler ayrı bir dalda durur; birleştirmeye ekip karar verir.

### 2.4 Fatih'e yazma izni ver (önerilir)

Bir dahaki sefere zip gerekmesin diye: GitHub'da depo → **Settings** → **Collaborators** → **Add people** → `fatih-bulut`.

---

# 3. PROJEYİ KURMA

### 3.1 Yeni dala geç

```
git switch sistem/guvenilirlik-katmani
```

### 3.2 Python ortamı

Python **3.12** gerekir. Kurulu mu diye bak:

```
py -3.12 --version
```

Sonra projeye özel ortamı oluştur:

```
py -3.12 -m venv .venv
```

### 3.3 PyTorch — yalnız birini seç

NVIDIA ekran kartı **varsa** (birkaç GB indirir):

```
.venv\Scripts\python -m pip install torch torchvision -i https://download.pytorch.org/whl/cu128
```

NVIDIA ekran kartı **yoksa**:

```
.venv\Scripts\python -m pip install torch torchvision
```

### 3.4 Diğer paketler

```
.venv\Scripts\python -m pip install -r requirements.txt
```

### 3.5 Modeli yerine koy

Zip'ten çıkan `yolo11n_visdrone_v3.pt` dosyasını projedeki `models` klasörüne kopyala. Adını değiştirme.

### 3.6 Kurulumu doğrula

```
.venv\Scripts\python scripts/setup_check.py
```

Paketlerin ve modelin yanında `[OK]` yazmalı. GPU satırındaki `[UYARI]` kurulumu bozmaz; ekran kartı yoksa sistem işlemcide, daha yavaş çalışır.

---

# 4. ÇALIŞTIRMA

### 4.1 Testler

```
.venv\Scripts\python -m pytest -q
```

Beklenen sonuç: `205 passed`.

### 4.2 Demo oturumu

Önce 30 karelik yapay oturumu üret:

```
.venv\Scripts\python scripts/make_demo_session.py
```

Modelsiz çalıştır:

```
.venv\Scripts\python scripts/run_local_session.py --session demo --detector none
```

Eğitilmiş modelle çalıştır:

```
.venv\Scripts\python scripts/run_local_session.py --session demo --detector real
```

İkisinde de `30 kare islendi` ve `Hata sayisi: 0` yazmalı. Aşama sürelerini görmek için:

```
.venv\Scripts\python scripts/timing_report.py --session demo
```

> Demo görüntüleri yapaydır. Hattın çalıştığını gösterir, **modelin başarısını göstermez.**

---

# 5. SORUN ÇIKARSA

| Gördüğün | Yapılacak |
|---|---|
| `not a git repository` | Yanlış klasördesin; `bitirmeprojesi` klasöründe terminal aç |
| `does not appear to be a git repository` (bundle) | `bitirme.bundle` proje klasörünün içinde değil |
| `Permission denied` ya da `403` | Başka bir GitHub hesabıyla girilmiş; kendi hesabınla gir |
| `refusing to allow ... workflow` | Girişin `workflow` izni yok. GitHub CLI kullanıyorsan: `gh auth refresh -s workflow` |
| `local changes would be overwritten` | Kaydedilmemiş değişikliğin var; önce commit'le ya da `git stash` ile kenara koy |
| `py` bulunamadı | Python 3.12'yi `python.org` adresinden kur, terminali yeniden aç |
| `[EKSIK] ...v3.pt` | Model dosyası `models` klasöründe değil |

---

# 6. PAKETTE OLMAYANLAR

- **Veri kümeleri** (VisDrone, HERIDAL, KITTI): yalnız yeniden eğitim ve ölçüm için gerekir. Kaynakları ve lisansları `docs/veri_karti.md` dosyasında.
- **Diğer modeller:** karşılaştırma deneylerinde kullanılanlar Fatih'te.

# 7. KONTROL LİSTESİ

- [ ] Dal GitHub'da görünüyor
- [ ] Fatih'e yazma izni verildi
- [ ] `setup_check.py` temiz
- [ ] 205 test geçti
- [ ] Demo oturumu hatasız çalıştı
- [ ] `bitirme.bundle` proje klasöründen silindi (commit'leme)
