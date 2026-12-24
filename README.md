# On Beş • Spor Toto V2

## İlk kurulum veya V1 yükseltmesi

1. ZIP’i bilgisayarda açın. GitHub’da anilaydis2-a11y/spor-toto deposunu açın veya [yeni bir Public depo](https://github.com/new) oluşturun. Varsayılan dal main olmalı. Ana tahminler deposunu değiştirmeyin.
2. Add file → Upload files ile docs klasörünü, update.py, test.py, aliases.json ve README.md dosyalarını köke yükleyin. Üst klasörü yüklemeyin. Commit changes ile kaydedin. V1 dosyaları kökte kalabilir. Yeni yayın yalnızca docs klasörünü kullanır.
3. Settings → Pages → Build and deployment → Source alanını **GitHub Actions** yapın. Actions kapalıysa Settings → Actions → General içinden GitHub eylemlerini etkinleştirin.
4. Depoda Add file → Create new file seçin. Adına tam olarak .github/workflows/toto.yml yazın. ZIP’teki TOTO-YML.txt içeriğini eksiksiz yapıştırıp main dalına kaydedin. Bu metin dosyası gizli klasördeki iş akışının aynısıdır. .github/workflows/toto.yml zaten yüklendiyse bu adımı atlayın.
5. Actions → Spor Toto V2 bölümünde ilk çalışmayı kontrol edin. Gerekirse Run workflow → main → Run workflow ile elle başlatın. Yeşil onaydan sonra Settings → Pages → Visit site bağlantısını açın. Beklenen adres https://anilaydis2-a11y.github.io/spor-toto/
6. Resmî listeyle maç sırasını ve kapanış saatini karşılaştırın. Program seçicisi daha sonraki haftalarda arşivi de gösterir. Haftalık CSV veya API anahtarı gerekmez.

## Nasıl çalışır?

- Saatin 11 ve 41. dakikalarında GitHub Actions kontrol planlar. GitHub gecikme uygulayabilir. Açık sekmeyi yenileyin. Public depolarda uzun hareketsizlikten sonra zamanlama devre dışı kalabilir.
- https://webapi.sportoto.gov.tr/api/GameRound üzerinden yayımlanmış ve kapanışı en yakın gelecek program seçilir. GameMatch/GetGameMatches/?gameRoundId=... yanıtındaki 15 maç kaynak sırasıyla alınır. Saat dilimi verilmeyen tarihler Türkiye saati kabul edilir. Geçersiz yanıt güncellemeyi durdurur ve son yayın korunur. API değişirse update.py uyarlanmalıdır.
- Öncelik tahminler/main/predictions/YYYY-MM-DD.json içindeki prediction.1x2 değerlerindedir. Tarih, ev ve deplasman eşleşmelidir. aliases.json küçük harfli, aksansız ve boşluksuz takım eşleştirmelerini içerir.
- Günlük veri yoksa tahminler/main/data lig CSV dosyalarından sezonun bugünden önceki sonuçları kullanılır. Ev sahibinin iç saha ve rakibin dış saha maçlarında iki tarafın golleri lig ortalamasına doğru düzeltilir ve bağımsız Poisson modeliyle 1/X/2 hesaplanır. En az dörder maç gerekir. Bu ayrı ön modelin başarı oranı doğrulanmadı. Kapsam E0, B1, T1, D1, I1, SP1, F1, N1, P1, E1, D2 ve SC0 ile sınırlı. Veri bulunamazsa seçim boş kalır.
- Kapanış sonrası son kayıt sabit kalır. Önceki haftaları korumak için docs/program.json dosyasını sonraki kurulumlarda ezmeyin. Son beş program içinde 21 günü geçmeyenler için match.fullTimeWin kontrol edilir. Bu gösterge normal maç sonucu esaslıdır. Özel kararlar ve noter sonuçları farklı olabilir. İsabet yalnızca seçimi ve sonucu olan maçlardan hesaplanır.
- Paket 24. programın ilk ön tahminlerini içerir. GitHub yayını ve zamanlama ancak kurulumdan sonra başlar. Tahminler kesin sonuç garantisi vermez.

## Sorun giderme

- git push reddedilirse Settings → Actions → General → Workflow permissions ile depo kurallarını kontrol edin. İş akışı program arşivini main dalına yazabilmelidir. Korumalı ana dal zorunluysa ayrı bir yayın deposu kullanın.
- Pages 404 verirse Source ayarını ve Actions günlüğünü kontrol edin. Ardından elle çalıştırın. Kaynak erişim hatasında son yayın korunur.
- Yerel kontrol için Python 3.11+, curl ve saat dilimi verisi gerekir. Proje kökünde python3 test.py, ardından python3 update.py ve python3 -m http.server 8000 --directory docs çalıştırın. http://localhost:8000 adresini açın.
