# On Beş · Spor Toto V3.4

Bu depo GitHub Pages için statik 1/X/2 tahminleri ve kupon hesaplayıcıları üretir. Bahis göndermez ve ödeme almaz. Geçmiş performans gelecekteki sonuçları garanti etmez.

## Kurulum ve günlük kullanım

- Mevcut V3.3.2 deposunda ana dizindeki dosyaları güncelleyin. program.json ve aliases.json korunmalıdır. .github/workflows/toto.yml, TOTO-YML.txt ile aynı olmalıdır. GitHub Pages kaynağı GitHub Actions olmalıdır.
- Actions → Spor Toto V3.4 → Run workflow ile elle çalıştırılabilir. main dalına her gönderimde ve her saatin 11. ve 41. dakikalarında kontrol planlanır. GitHub zamanlamayı geciktirebilir.
- test.py çevrimdışı 35 test çalıştırır. update.py kökteki program.json arşivini günceller. Güncel doğrulama bilgisi status.json olarak üretilir. Her kontrolde saati yeniden yayımlamak için _site dizini sıfırdan kurulur. Yalnız değişen program.json depoya kaydedilir.
- Pages için index.html, app.js, program.json ve status.json birlikte kullanılır. status.json ve _site dizinini ana dala eklemeniz gerekmez. Önceki sürümden kalan editor.html, editor.js, ayarlar.json, program.csv ve ornek.csv bu akışta kullanılmaz.
- Çalışma özetinde eksik veya önbellekten gelen maçların numaraları ve bekleyen programlar görülür. Veri sorunu çözüldüğünde iş akışını baştan çalıştırın. Sadece health görevini tekrarlamak aynı uyarıyı verir. GitHub Actions yetkisi ya da dal koruma sorunu varsa update günlüğünde git push adımını inceleyin.

## Veri ve sonuç politikası

- Kaynak webapi.sportoto.gov.tr üzerindeki GameRound ve GameMatch/GetGameMatches servisleridir. Kapanışı en yakın açık programdan sıra korunarak 15 farklı maç alınır. Kaynakta saat dilimi belirtilmemişse Türkiye saati kullanılır.
- tournamentId tek başına güvenilir değildir. gameRoundId sıfırsa eski biçim, istenen program numarasıysa yeni biçim kullanılır. Örneğin 45 yalnız yeni biçimde Almanya ile eşleştirilir. LEAGUES tablosunda doğrulanmamış liglere otomatik tahmin üretilmez. Bu yaklaşım yeni turnuvalarda kapsama oranını düşürebilir. Lig ve takım eşleştirmeleri doğrulandıktan sonra tabloya eklenmelidir.
- Ana motor V3-AD180-R8, tahminler/main/data dizininde önceki iki sezon ve mevcut sezonun hesap gününden önceki skorlarını kullanır. Belçika B1 için en az yedi günlük gecikmede Football-Data ek skorları geçmişle karşılaştırılır. Örtüşme veya takım kontrolü geçmezse ek skorlar reddedilir. Motorun ağırlıkları V3.3.2 ile aynıdır.
- Aynı maç için doğrulanmış V3 son hesabı korunabilir. Günlük yedek için tahminler/main/predictions/YYYY-MM-DD.json içinde fixture.league_code, tarih ve iki takım tekil eşleşmelidir. Karşılaştırma modelleri ana seçimleri değiştirmez. Son hesap saati kaydedilen tahmin sürümüne, kontrol saati yayınlanan son program kontrolüne aittir. İki saati aşan kontroller için uyarı görünür.
- Kapanıştan sonra tahminler değiştirilmez. Son beş kapanmış program ve varsa daha eski bekleyen bir program dönüşümlü denetlenir. Maç kimliği, turnuva, saat, normalize edilmiş takım adları ve mevcut kulüp kimlikleri doğrulanır. Değişen kimlikler elle incelenene kadar sonuç bağlanmaz. Eski kayıtların doğrulanmamış sonuçları başarıya katılmaz.
- Yalnız normal skor ile fullTimeWin uyumluysa ve özel karar işareti yoksa sonuç isabete girer. noterWin işaretinde görünen kod ayrı tutulur. Kesin kupon sonucu için resmî ilanı kontrol edin. Model karşılaştırmasına tüm modellerin tekil tercih yaptığı ortak maçlar girer. Eşit olasılıklar ana seçimde boş bırakılır. Bütçe hesabında eşitlik sırası 1, X, 2’dir.

## Eksik veri

- partial eksik olasılık, cached korunan tahmin, ok tamamlanan program, archive açık program bulunmaması anlamına gelir. empty sıfır tahminli yeni program, offline kaynağın doğrulanamaması anlamına gelir. Son iki durumda uyarılı yayın ardından health adımı bilerek hata verir. Sağlam arşiv yoksa ya da testler geçmezse yayın yapılmaz.
- Eksik tahminde kullanıcı sabit tekli seçebilir. Bu seçimlere yapay olasılık verilmez. Kalan maçlar bağımsızlık varsayımıyla en yüksek toplam kapsama için değerlendirilir. Tüm maçlar eksikse otomatik öneri kapalıdır. Kolon bedeli 10 TL ve varsayılan tekli alt sınırı beştir. Bu hesap kârlılığı ölçmez.
- Programın ilk açılışta yüklenmesi gerekir. Yeni tahminler yayımlandığında açık sayfayı yenileyin. Kaynak erişimi kesildiğinde son kayıt güncelmiş gibi yorumlanmamalıdır.

## Yerel sınama

Python 3.11+, Node.js 20+, curl ve Europe/Istanbul saat dilimi verisi gerekir. Testler ek Python paketi istemez. Çalışmayı ayrı bir kopyada yapın. update.py gerçek kaynakları okur ve yerel program.json dosyasını günceller.

```sh
python3 test.py
TOTO_ROOT=1 python3 update.py
TOTO_ROOT=1 python3 update.py --check
python3 -m http.server 8000 --bind 127.0.0.1
```
