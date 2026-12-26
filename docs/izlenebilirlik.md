# İzlenebilirlik (B8, NFR_007)

Her oturumun kayıtlarına, sonucu üreten koşunun kimliği eklenir (`kosu_kimligi` tablosu):

| Alan | Ne |
|---|---|
| `model_path`, `model_sha256` | ağırlık dosyası ve özeti |
| `config_json`, `config_sha256` | kullanılan ayarın tamamı ve özeti |
| `files_json` | kamera ve kanıt sınırı dosyalarının özetleri |
| `git_commit` | kod sürümü |
| `git_diff_sha256` | commit'lenmemiş değişiklik varsa özeti; boşsa kod temizdir |
| `seed` | tohum (`session.seed`), RANSAC dahil |
| `environment_json` | Python ve kütüphane sürümleri |

Bir karardan geriye gitmek için:

```powershell
py scripts/trace_decision.py --observation 1
```

Yol: gözlem → kare → oturum → koşu. Kod: `src/uav_perception/provenance.py`,
test: `tests/test_traceability.py`.

Demo oturumu iki kez koşuldu, çıktı dosyası birebir aynı çıktı.

## Sınırlar

- `git_diff_sha256` değişiklik **olduğunu** gösterir, değişikliğin kendisini saklamaz. Rapora girecek
  sonuçlar temiz koddan üretilmelidir. Git'e eklenmemiş yeni dosyalar bu özete girmez.
- Aynı oturum adı yeniden koşulursa eski kayıt silinir (önceki davranış).
- Resmî JSONL çıktısına alan eklenmedi; biçimi protokol belirler.
- Bu değişiklikten önce yazılmış oturumlarda kimlik yoktur.
