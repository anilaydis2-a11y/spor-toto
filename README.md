# On Beş · Spor Toto V4.6.0

[Canlı site](https://anilaydis2-a11y.github.io/spor-toto/) · [Android 1.6.0](https://raw.githubusercontent.com/anilaydis2-a11y/spor-toto/55db920b2e748ad9e7f9a66659359da380b488ae/OnBes-1.6.0.apk)

Medya Tahminleri ekranında Haber bulunanlar filtresini kullanın. Açık skor tahminleri mevcut hesapla gösterilir. Haberler ayrı saklanır. Otomatik tarama, tanımlı yayınların dizinlerindeki maç bağlantılarını seçer ve iki takımı başlıkta doğrular. Son sekiz gündeki maç öncesi yazılarda belirli kelime kalıplarıyla eksikler, taktik, form ve motivasyon konularını işaretler. Türkçe konu etiketleri otomatik, ayrıntılı Türkçe notlar editoryaldir. Bütün interneti veya tüm haberleri kapsamaz.

Yorum eğilimi, açık favori veya beraberlik ifadesi eşleşen ve kapanıştan önce alınmış en az iki farklı yayının oy dağılımıdır. Her yayının tek oyu vardır. Çelişkili tercihler elenir. Bu bir kamuoyu anketi veya sonuç olasılığı değildir. Kapanıştan sonra eklenen kaynaklar yalnızca okunabilir. Hiçbir haber, tercih veya konu etiketi Form 3.5 hesabına veya kuponlara girmez.

press_notes.json ilk kayıtları, press_review.py otomatik taramayı içerir. program.json içindeki pressReview maç kimliği, takım adları ve saat ile korunur. Eski programın kesinleşmiş medya tahminleri ayrı kalır. Ana model AC Monza adını Monza ile eşler. [TFF](https://www.tff.org/default.aspx?pageID=267&ftxtID=52254) ve [Liga Portugal](https://www.ligaportugal.pt/news/29540/final-four-leva-seis-dias-de-festa-ao-coracao-de-leiria) bilgileriyle iki yarı final tarafsız saha listesine eklendi. Yeni kupa maçları için saha ve kimlik ayrıca doğrulanmalıdır.

## Önceki sürümler

Bu depo GitHub Pages için statik 1/X/2 tahminleri ve kupon hesaplayıcıları üretir. Bahis göndermez ve ödeme almaz. Geçmiş performans gelecekteki sonuçları garanti etmez.

## V4.5.1 · Kaynak denetimi ve tarafsız saha

[Web](https://anilaydis2-a11y.github.io/spor-toto/) · [Android 1.5.1](https://raw.githubusercontent.com/anilaydis2-a11y/spor-toto/89651f944470515c3da820f90f91c543de69726c/OnBes-1.5.1.apk)

- 26. programdaki Galatasaray – Tümosan Konyaspor için [TFF duyurusu](https://www.tff.org/default.aspx?pageID=267&ftxtID=52255) ve [kulüp duyurusu](https://www.galatasaray.org/haber/futbol/super-kupa-yari-final-maci-biletleri-satisa-cikti/61728) esas alındı. Bu tek karşılaşmada Form 3.5 iki saha sırasıyla çalışır. Tahminler aynı takım sırasına çevrilip ortalaması alınır. Süper Lig geçmişiyle normal süre için yapılan bu yaklaşımın doğruluğu kupalarda ayrıca ölçülmedi.
- Piyasa sekmesi SporTotoHedef15 ana bültenini ve gerekirse [gelecek hafta bültenini](https://www.sportotohedef15.com/sportoto_gelecek_yorumlar.php) tarar. İkisi de aynı aracıya aittir. Platform tercihleri doğrudan API verisi değildir. 26. program için piyasa_1554.json tarihli bir yedektir. Yedek aktarımında program, kapanış, maç saatleri ve kimlikler kontrol edilir. Kapanıştan önce en fazla 48 saatlik yedek alınır. Kapanış öncesi kayıtlar arşivde korunur.
- Medya için Sky Sports, AS, Sky Sport Italia ve Fotomaç taramaları eklendi. Yalnızca açık tahminler değerlendirilir. Yüzde için iki ayrı yayın gerekir. Tek yayın ve erişim sorunları ayrıca gösterilir. Piyasa ve medya, motoru veya kupon seçimlerini etkilemez.
- Android 1.5.1 yeni kaynak bağlantılarını ve uyarıları içerir. Bilyoner küçük penceresi ve elle işaretleme korunur.

## V4.5.0 · Performans

[Performans ekranı](https://anilaydis2-a11y.github.io/spor-toto/#performans) · [Android 1.5.0](https://raw.githubusercontent.com/anilaydis2-a11y/spor-toto/8657efdd999c3d257fda6ef9412e34d95783de4a/OnBes-1.5.apk)

- Dönem listesinden arşivi, 1 Temmuz’da başlayan sezonu veya kapalı bir programı seçin. Karşılaştırma listesinde mevcut kaynakların tamamı, piyasa platformları veya motorla tek bir kaynak karşılaştırılabilir.
- Ortak maçlar, her seçili kaynakta tek ilk tercihi olan aynı maçları sayar. Kaynak bazında görünüm her kaynağın geçerli tüm tercihlerini sayar. Farklı sayıda maçın oranlarını doğrudan sıralamak yanıltıcı olabilir.
- Yalnızca doğrulanmış normal skorlar ve kapanış öncesi tahminler kullanılır. Maç bazında seçim, ilgili kaynakta en yüksek yüzdeyi alan 1, X veya 2’dir. Eşit ilk tercihler ve eksik kayıtlar isabetten hariç tutulur. Medya için en az iki ayrı yayın gerekir.
- Her karşılaştırma salt okunurdur. Tahmin motoru, kupon hesapları ve cihazdaki kayıtlar aynı kaldı. Arşiv, mevcut program.json içinde marketArchive ve mediaArchive alanlarını kullanır. Eski haftalarda kapanış öncesi kaydedilmeyen veriler sonradan üretilmez.
- Android 1.5.0 sürüm kodu 6. Yalnızca internet izni kullanılır. APK ve SHA-256 dosyası kök dizindedir.

## V4.4.0 · Sonuçlar, piyasa arşivi ve Kuponlarım

- Sonuçlar seçilen kapalı haftayı açar. Açık programda son kapanan haftayı gösterir. Skorla sonuç kodu eşleşene kadar geçici skor isabete girmez.
- Açılışta program.json okunur. GitHub Actions her programın marketArchive alanını aynı dosyada saklar. Kısmi güncellemelerde maç ve platform başına zaman damgası korunur. Takımlar, maç saati, maç kimliği ve kapanış eşleşmelidir. 24. ve 25. hafta için kapanış öncesi kayıtlar piyasa_1552.json ve piyasa_yedek.json içindedir. Bunlar son dakika verisi olmayabilir. Piyasa ve medya ana tahminlere girmez.
- Açık programda tam seçimli kuponu Tümü, Kupon Hesapla veya Bakiyeli Kupon üzerinden kaydedin. Maç maç seç taslağı haftaya özgüdür. Açık kuponları kaydetmeden önce eksik maçları tamamlayın. Kuponlarım bölümündeki kayıtlar tarayıcı veya uygulama depolamasındadır. İki ortam ayrı çalışır. Verileri temizlemek kayıtları siler. Kayıtlar ödeme veya bahis belgesi değildir.
- Yeni program biçiminde 129 numaralı turnuva SP1 ile eşleştirildi. Takım adları arasında Malaga CF destekleniyor. Form 3.5 hesaplama yöntemi aynı kaldı.
- Android 1.4.0, sürüm kodu 5. İndirme bağlantısı sürümün Git kaydına sabitlenmiştir. Uygulama yalnız internet izni kullanır. Küçük pencere korunur. Bilyoner seçimleri elle yapılır.
- Güncellemede değişen dosyaları kök dizine birlikte ekleyin. Mevcut program.json dosyasını ve .github/workflows/toto.yml akışını koruyun. python3 test.py ile çevrimdışı testleri çalıştırın. Yayındaki index.html dosyasını kaynak şablon yerine kullanmayın.
- Aşağıdaki sürüm notları geçmişe aittir.

## V4.2.2 · Bilyoner kontrol listesi

- Açık ve doğrulanmış programda Tümü, Kupon Hesapla içindeki Maç maç seç ve Bakiyeli Kupon ekranlarından **Bilyoner listesi** açılır. 15 geçerli seçim gerekir. Tek kupon en fazla 2.500 kolon olabilir. Hesap 10 TL/kolon üzerinden yapılır. Hızlı hesapta seçilen dağılım otomatik olarak maçlara eşleştirilir. Listeyi açmak elle yapılan seçimleri değiştirmez. Dağılımı maçlara uygula düğmesi aynı listeyi elle düzenlemeye açar ve önceki elle seçimleri değiştirir.
- V4.2.1 ile Kupon Hesapla ve Bakiyeli Kupon bölümlerinin üstünde Bilyoner Listesi düğmesi her zaman görünür. Maç maç seç bölümünde 15 seçimi tamamlayın. Bakiyeli Kupon bölümünde bütçeyi girip Kupon oluştur düğmesine basın. Hedefi değiştirirseniz kupon ve liste birlikte güncellenir. Bütçe değişince yeni kupon oluşturana kadar eski listeye erişim kapanır. Her bölüm kendi seçimlerini kullanır.
- Seçimleri maç sırasıyla kontrol edin. İşaretler yalnızca sayfa açıkken korunur. Listeyi indir düğmesi TXT dosyası oluşturur. Dosya kişisel kontrol içindir. Bilyoner'e otomatik yüklenmez.
- Bilyoner’i aç düğmesi üç sekmede de https://www.bilyoner.com/ ana sayfasını yeni sekmede açar. Spor Toto bölümüne geçip programı, maç adlarını, sırasını, seçimleri ve fiyatı orada karşılaştırın. Kapanış kontrolü cihazın saatine bağlıdır. Resmî program ve ücret geçerlidir. 18+
- On Beş, Bilyoner şifresi istemez. Hesaba bağlanma, kupon aktarma, ödeme ve bahis gönderme işlevi yoktur. Bilyoner'in kendi paylaşım özelliği için https://yardim.bilyoner.com/hc/tr/articles/17416637465233 adresine bakın. Herhangi bir şifre, oturum bilgisi veya anahtarı GitHub'a eklemeyin.
- Ana motor, piyasa verisi, kupon optimizasyonu ve sonuç değerlendirmesi değişmedi.

## V4.1.1 · Maç listesinin yüklenmesi

- GitHub Actions içindeki doğrulama adımı, yayına giden index.html dosyasına doğrulanan program ile durum bilgisini ve aynı sürümün arayüz kodunu ekler. Başlangıçta ek dosya indirme gerekmez. Depodaki şablon korunur. GitHub iş akışının adı Spor Toto V3.4 olarak kalır.
- Tarayıcıda Array.at ve Object.hasOwn desteği aranmıyor. İki kupon aracından birindeki başlatma sorunu maç listesini engellemez. Betik çalışmazsa ilk programın maçları ve mevcutsa yayın anındaki tarihli piyasa kaydı basit görünümde sunulur. Bu görünüm otomatik yenilenmez.
- Piyasa Tahminleri sekmesinde güncel kaynak erişilemezse sadece birebir eşleşen programın tarihli son kaydı kullanılabilir. 25. program için paketle gelen kayıt 29 Aralık 2026 saat 09.15 Türkiye saatinde alınmıştır. Kapanıştan sonra yeni yayın bu kaydı kullanmaz. Sonraki programlar için kaynak erişimi veya aynı haftaya ait geçerli kayıt gerekir. Bir kaynağın HTTP 403 döndürmesi hâlâ mümkündür.
- Tahminler, arşiv, isabet ve kupon hesaplama yöntemleri aynı kalır. Son yayını görmek için sayfayı yenileyin. Yerel ortamda yayın çıktısını oluşturmak için ayrı bir kopyada python3 update.py --check --page çalıştırın. Bu komut o kopyadaki index.html dosyasını oluşturur.

## V4.1 · Ligler ve güncel sonuçlar

- Spor Toto’nun yeni bülten biçiminde 52 İngiltere Championship (E1), 566 Portekiz üst ligi (P1) olarak eşleştirildi. Eski biçimin kodları aynı kaldı. İki takımın da ilgili ligde güncel sezon kaydı aranır. Swansea City, Cardiff City ve Queens Park Rangers gibi adlar veri sağlayıcının yazımıyla eşleştirilir.
- Form 3.5 yine tahminler deposunun geçmişini kullanır. Football-Data üzerinden sadece takımlar, tarih ve normal süre skorları okunur. Ana verinin bu sezonki geçmişi tam örtüşürse daha yeni ve hesap gününden önceki bitmiş maçlar eklenir. Tekrarlanan satır, çelişki, aynı gün iki maç veya tanınmayan yeni takım varsa ek sonuçlar kullanılmaz.
- lig_skorlari.json, 25. program için kontrol edilen 26 eksik lig skorunun yedeğidir. İngiltere Premier Lig 27 Aralık, Championship 26 Aralık, Portekiz 28 Aralık 2026 tarihine kadar. Çevrimiçi ek kaynak boşsa, ana kayıtla aynıysa veya erişilemiyorsa yalnızca aynı sezon ve birebir aynı geçmişle çalışır. Veri çelişirse yedek devreye girmez. Sezon geçmişi değiştiğinde eski yedek otomatik devre dışı kalır. Bu dosyayı elle güncellemek gerekmez.
- Maç detaylarında son lig skoru ve varsa eklenen skor sayısı gösterilir. Son skor en az yedi gün gerideyse tarih uyarısı korunur. Lig aralarında bu normal olabilir. Sonuçlar, kupon kuralları ve olasılık hesabı korunur. Piyasa kısaltmaları yalnızca tercih ekranında kullanılır. Oranlar model girdisi değildir.
- Kaynaklar https://github.com/anilaydis2-a11y/tahminler/tree/main/data ve https://www.football-data.co.uk/data.php. Bu paket tahminler deposunda değişiklik gerektirmez.

## V4.0 · Sonuçlar

- Tümü sekmesinde Sonuçları gör bağlantısı bulunur. Sonuçlar sekmesi veya #sonuclar adresi, arşivde en az bir tahmini değerlendirilebilen en yeni kapanmış programı açar. Henüz değerlendirilen tahmin yoksa en yeni kapanmış hafta açılır. Diğer haftalar tarih seçicisinden veya haftalık arşivden açılır. Sonuçlara bakmak açık programdaki kuponu değiştirmez.
- Her maçın kapanışta saklanan ana 1/X/2 olasılıklarından en yüksek olan tek tercih normal süre skoruyla karşılaştırılır. Eşit en yüksek olasılık, eksik tahmin ve özel kararlar hariç tutulur. Uyuşmayan ve doğrulanmayan skorlar bekler. Sonuç, Spor Toto tarafından bildirilen normal süre skoru ve maç sonucu kodu uyuştuğunda değerlendirilir.
- Haftalık isabet doğru / (doğru + yanlış) olarak hesaplanır. Payda sıfırsa çizgi gösterilir. Tüm arşiv oranının paydası tüm haftalardaki değerlendirilen maçların toplamıdır. Dağılım satırları gerçek maç sonucuna göre gruplanır. Filtreler yalnızca görünür listeyi değiştirir. Bu ekran kullanıcı kuponunun isabetini ölçmez.
- Sonuçlar program.json içinde tutulur. Arşivdeki kapanmış tahminler yeniden hesaplanmaz. Kayıt bulunmayan haftalar için sonradan tahmin üretilmez. İlk beş kapanmış program ve varsa daha eski eksik haftalardan biri sırayla kontrol edilir. Yeni bülten alınamazsa kapalı programların sonuçları ayrıca denenir.
- GitHub Actions yayınından sonra açık sayfayı yenileyin. Veriler yayın sıklığına ve resmî skorların açıklanmasına bağlıdır. Kaynak https://webapi.sportoto.gov.tr/api/GameMatch/GetGameMatches/?gameRoundId=1552 bağlantısındaki program numarasına göre değişir.

## V3.9.1 · Piyasa Tahminleri

- GitHub Actions, açık programda HTTPS üzerinden SporTotoHedef15 bültenini okur. İşlem günlüğünde HTTP durumu, curl çıkış kodu ve indirilen bayt sayısı görünür. Kaynak boşsa veya yanıt alınamazsa son Pages yayını ve paketle gelen 25. program kaydı kontrol edilir. Son yayın kontrolü yalnızca anilaydis2-a11y/spor-toto deposunda çalışır. Her platform için uygun en yeni kayıt kendi okuma saatiyle sunulur.
- Tarayıcı, sekme açıldığında üç ana platformun verisi eksikse, yedekten alınmışsa veya bir saatten eskiyse aynı kaynağı doğrudan okumayı dener. Yenile düğmesiyle de deneyebilirsiniz. Bu bağlantı için çerez ve yönlendiren sayfa bilgisi gönderilmez. İstek kaynak sunucusuna ulaşırsa sunucu IP adresinizi görebilir. Kaynağın tarayıcıdan okumaya izin vermesi gerekir.
- Son doğrulanmış bülten bu tarayıcıda onbes.market.v1 adıyla yerel olarak saklanabilir. Son kayıt yalnızca açık programın kimliği, kapanışı, maç kimlikleri, saatleri ve takımları eşleşiyorsa en fazla 48 saat gösterilir. Kapanıştan sonra veya yeni programda eski kayıt kullanılmaz. Yedek kullanılınca “Son kayıt” ibaresi ve okuma saati gösterilir. Hiçbir geçerli kaynak yoksa değer üretilmez.
- piyasa_yedek.json tek seferlik bir başlangıç kaydıdır. Her hafta elle güncellemeniz gerekmez. Tarayıcı ana tahminleri, bütçeyi veya kullanıcı seçimlerini piyasa kaynağına göndermez.

### Görüntülenen veriler

- Yeni sekme her maç için platform bazında 1, X ve 2 oynanma yüzdelerini gösterir. 1 ev sahibi, X beraberlik, 2 deplasman tercihidir. Tüm platformları veya tek bir platformu seçebilirsiniz. En yüksek değerler koyu yeşildir. Eşitlikte tüm birinciler işaretlenir.
- Veriler https://www.sportotohedef15.com/ üzerindeki güncel bültenden alınır. Kaynakta Bilyoner, Nesine ve Misli adıyla gösterilen kullanıcı tercihleri aktarılır. Platformların resmî API bağlantısı yoktur. Alındı zamanı bültenin okunduğu Türkiye saatidir. Platformların kendi güncelleme zamanı ve örneklem büyüklüğü bilinmiyor.
- Her açık program kontrolünde piyasa.py, ilgili programın maç kimliklerini, saatini ve takım adlarını alır. Kaynaktaki başlıkları, ev ve konuk takımı, gün ve dakikayı doğrular. Maç sırası eşleştirme için kullanılmaz. Birden çok eşleşme, mükerrer oran veya bozuk satırda ilgili veri gösterilmez. Toplamı %98 ile %102 arasında kalan yüzdeler olduğu gibi gösterilir.
- Yayın paketinde piyasa verileri status.json içindeki market bölümüne yazılır. Tahminler daha önce program.json dosyasına kaydedilir. Oynanma oranları tahmin olasılığı olarak kullanılmaz. Form 3.5, kupon seçimi, hedefler ve fiyat hesabı değişmez. Piyasa kaynağı erişilemezse tahmin yayını devam eder. Eski programlara başka bir haftanın tercihleri aktarılmaz. Piyasa geçmişi ayrıca arşivlenmez.
- Kaynak aynı biçimde Oley, Tuttur veya İddaa verisi yayımlarsa eşleşen platform da gösterilir. Şu an Oley için doğrulanabilen otomatik kaynak yok. İsteğe bağlı olarak ana dizine oley.json eklenebilir. Aşağıdaki örnekteki rakamlar şema örneğidir. Gerçek verileri, program.json içindeki program ve maç kimliklerini ve saat dilimli gözlem zamanını kullanın.

```json
{"roundId": 100, "observedAt": "2026-01-01T12:30:00+03:00", "games": {"12345": [44, 26, 30]}}
```

- oley.json içinde sadece doğrulanmış yüzdeleri 1, X, 2 sırasıyla belirtin. Elle girilen kayıt, kontrol anında en fazla iki saatlikse ve açık programla eşleşiyorsa gösterilir. Otomatik Oley verisi varsa önceliklidir. Kullanıcı bilgisi veya giriş anahtarı eklemeyin. Bu dosya normal kurulumda gerekli değildir.

## V3.8 · Bakiyeli Kupon stratejileri

- Bütçeyi girin ve 15, 14+, 13+ veya 12+ hedeflerinden birini seçin. Başlangıçta 15 seçilidir. Kupon oluşturulduktan sonra hedefi değiştirince sistem aynı bütçeyle yeniden hesaplar. Kopyalanan liste hedefi de içerir.
- Amaç en az bir kolonun hedefe ulaşma olasılığını en yüksek düzeye çıkarmaktır. Tam kombinasyonda en iyi kolonun doğru sayısı, gerçek sonucu işaretli sonuçlardan biri olan maçların sayısına eşittir. Kolonlar birbirinden bağımsız kabul edilmez. Maçlar birbirinden bağımsız varsayılır.
- Her maç için işaretli sonuçların olasılıkları toplanır. 15 hedefinde tüm maçların kapsanma olasılığı hesaplanır. Diğer hedeflerde en fazla 1, 2 veya 3 maçın kaçması kabul edilir. Her kolon sayısında, bu hata eşiklerinin hepsinde başka bir seçeneğin gerisinde kalan kısmi planlar elenir. Hedef olasılıkları eşitse daha az kolon seçilir.
- Eksik tahminde 14+, 13+ ve 12+ kapanır. 15 modunda sabit tekli girdiğiniz eksik maçlara olasılık atanmaz. Kalan maçlar için mevcut olasılıklar kullanılır.
- Farklı hedefler aynı listeyi üretebilir. Model ikramiye, kazanç veya geçmiş isabet oranını eniyilemez.

## Kupon başına 2.500 kolon

- Sabit tekli sayısı koşulu kaldırıldı. Sistem bir tam kombinasyonlu kupon hesaplar. Birden fazla kupona otomatik bölme yapmaz.
- Maç sayısı 15, kolon bedeli 10 TL. Kolon sayısı 2 üzeri çiftli sayısı ile 3 üzeri üçlü sayısının çarpımıdır. 136 olası dağılımdan 50 tanesi 2.500 kolona sığar. Tekli sayısı 4 ile 15 arasında olabilir. 3 tekli bırakıldığında 12 çiftli bile 4.096 kolon oluşturur.
- Hızlı hesap seçilen tekli sayısına uygun en fazla üçlüyle başlar. Çiftli ve üçlü menülerinde sadece uygulanabilir sayılar görünür. Maç maç seç modunda sadece sınırı aşan değişiklikler kapanır. Diğer maçlarda seçim sayısı azaldığında tekrar açılırlar.
- En yüksek tam kombinasyon 5 tekli, 8 çiftli, 2 üçlü ile 2.304 kolon ve 23.040 TL tutar. 2.500 sayısı yalnızca 2 ve 3 çarpanlarıyla oluşturulamaz.
- Bakiyeli Kupon 10 ile 999.999.999 TL arası tam sayı kabul eder. Sistem bütçeyi veya kolon sınırını aşan dağılımları eler. Tahmini kapsama göre daha az kolon seçilebilir. Kalan tutar girilen bütçeden kupon bedeli çıkarılarak hesaplanır.

## Tümü ve kupon hesaplarında ortak tahmin

- Form 3.5 artık açık programdaki ana modeldir. Sürüm numarası V4.2.2 olan site, V3.5 ile gelen toto_engine.py dosyasının analyze35 hesabını kullanır. update.py maçın ana olasılıklarını program.json içindeki p alanına [1, X, 2] sırasıyla kaydeder. Ana model Form35 ise p ile models.Form35 birebir aynı olmalıdır. V3 karşılaştırma için models.BaseV3 alanında saklanır.
- Tümü, Beraberlik analizi, Kupon Hesapla ve Bakiyeli Kupon, ekranda ve seçim yaparken yalnızca p alanını kullanır. Ekran her yüzdeyi bir ondalığa yuvarlar. Bu nedenle toplam %99,9 veya %100,1 olabilir. Hesaplamalar yuvarlanmamış değerlerle yapılır. Maç ayrıntısında diğer modellerin değerleri sadece karşılaştırma için gösterilir.
- Form 3.5 her lig için gol beklentilerini ve takımların son beş lig maçını kullanır. X olasılığı son puan farkı, gol temposu ve beraberlik eğilimi gibi bilgilerle tahmin edilir. İkinci lojistik model kalan olasılığı ev ve deplasman arasında dağıtır. Gol beklentisi hücum ve savunma verisine dayanır. Son maçlar eskiden yeniye sıralanır.
- Eğitimde gol beklentileri ilgili ayın ilk gününden önceki lig skorlarıyla hesaplanır. Form bilgileri maç gününden önceki sonuçlardan çıkarılır. En az 100 eğitim örneği ve 60 beraberlik dışı örnek gerekir. Form hesaplanamadığında V3, lig tahmini yoksa ve eşleşme güvenliyse günlük yedek kullanılabilir. Önceden hesaplanmış aynı maça ait son geçerli kayıt korunabilir. Kaynak ve uyarılar maç satırında görünür. Açık program doğrulanamazsa son dosya aynen gösterilir.
- Maç maç seç ana modelin tekli tercihleriyle açılır. Hızlı hesap ekranındaki Dağılımı maçlara uygula düğmesi seçilen sayılara uygun listeyi hazırlar. Eksik tahminde bu düğme kapalıdır. Kendi işaretleriniz ana tahminleri veya diğer sekmeyi değiştirmez. Sıfırla maç bazında ana seçimleri geri getirir.
- Bakiyeli Kupon, aynı olasılıklarla bütçeye ve 2.500 kolon sınırına uyan hedefe ulaşma olasılığı en yüksek dağılımı arar. Her maçta seçilen sonuçların olasılıklarını toplar. 15 hedefinde bu değerlerin çarpımını karşılaştırır. Eşitlikte daha ucuz listeyi seçer. Ayrı tahmin modeli yoktur. 10 TL bütçede her maçın ilk tercihi kullanılır.
- 745 ortak maçlık V3.5 geriye dönük incelemesinde Form 3.5 tekli seçimde 386, V3 ise 395 doğru tahmin yaptı. İlk iki tercih arasında doğru sonuç bulunma sayıları sırasıyla 582 ve 579 oldu. Bu ölçüm belirli bir bütçedeki kupon başarısını ölçmez.

## Kurulum ve günlük kullanım

- V4.2.1 kurulu depoda index.html, app.js, update.py, test.py ve README.md dosyalarını ana dizine birlikte yükleyin. program.json ve aliases.json korunmalıdır. .github/workflows/toto.yml, TOTO-YML.txt ile aynı olmalıdır. GitHub Pages kaynağı GitHub Actions olmalıdır.
- Actions → Spor Toto V3.4 → Run workflow ile elle çalıştırılabilir. main dalına her gönderimde ve her saatin 11. ve 41. dakikalarında kontrol planlanır. GitHub zamanlamayı geciktirebilir.
- test.py çevrimdışı 101 test çalıştırır. update.py kökteki program.json arşivini günceller. Güncel doğrulama bilgisi status.json olarak üretilir. Her kontrolde saati yeniden yayımlamak için _site dizini sıfırdan kurulur. Yalnız değişen program.json depoya kaydedilir.
- Pages için index.html, app.js, program.json ve status.json birlikte kullanılır. status.json ve _site dizinini ana dala eklemeniz gerekmez. Önceki sürümden kalan editor.html, editor.js, ayarlar.json, program.csv ve ornek.csv bu akışta kullanılmaz.
- Çalışma özetinde eksik veya önbellekten gelen maçların numaraları ve bekleyen programlar görülür. Veri sorunu çözüldüğünde iş akışını baştan çalıştırın. Sadece health görevini tekrarlamak aynı uyarıyı verir. GitHub Actions yetkisi ya da dal koruma sorunu varsa update günlüğünde git push adımını inceleyin.

## Veri ve sonuç politikası

- Kaynak webapi.sportoto.gov.tr üzerindeki GameRound ve GameMatch/GetGameMatches servisleridir. Kapanışı en yakın açık programdan sıra korunarak 15 farklı maç alınır. Kaynakta saat dilimi belirtilmemişse Türkiye saati kullanılır.
- tournamentId tek başına güvenilir değildir. gameRoundId sıfırsa eski biçim, istenen program numarasıysa yeni biçim kullanılır. Örneğin 45 yalnız yeni biçimde Almanya ile eşleştirilir. LEAGUES tablosunda doğrulanmamış liglere otomatik tahmin üretilmez. Bu yaklaşım yeni turnuvalarda kapsama oranını düşürebilir. Lig ve takım eşleştirmeleri doğrulandıktan sonra tabloya eklenmelidir.
- Form modelinin temelindeki V3-AD180-R8, tahminler/main/data dizininde önceki iki sezon ve mevcut sezonun hesap gününden önceki skorlarını kullanır. Desteklenen liglerde sezon içinde en az 20 skor ve son skor üzerinden en az iki takvim günü varsa Football-Data ek skorları geçmişle karşılaştırılır. Örtüşme veya takım kontrolü geçmezse ek skorlar reddedilir. V3 tabanının ağırlıkları V3.3.2 ile aynıdır.
- Aynı maç için doğrulanmış son hesap korunabilir. Günlük yedek için tahminler/main/predictions/YYYY-MM-DD.json içinde fixture.league_code, tarih ve iki takım tekil eşleşmelidir. Karşılaştırma modelleri ana seçimleri değiştirmez. Son hesap saati kaydedilen tahmin sürümüne, kontrol saati yayınlanan son program kontrolüne aittir. İki saati aşan kontroller için uyarı görünür.
- Kapanıştan sonra tahminler değiştirilmez. Son beş kapanmış program ve varsa daha eski bekleyen bir program dönüşümlü denetlenir. Maç kimliği, turnuva, saat, normalize edilmiş takım adları ve mevcut kulüp kimlikleri doğrulanır. Değişen kimlikler elle incelenene kadar sonuç bağlanmaz. Eski kayıtların doğrulanmamış sonuçları başarıya katılmaz.
- Yalnız normal skor ile fullTimeWin uyumluysa ve özel karar işareti yoksa sonuç isabete girer. noterWin işaretinde görünen kod ayrı tutulur. Kesin kupon sonucu için resmî ilanı kontrol edin. Model karşılaştırmasına tüm modellerin tekil tercih yaptığı ortak maçlar girer. Eşit olasılıklar ana seçimde boş bırakılır. Bütçe hesabında eşitlik sırası 1, X, 2’dir.

## Eksik veri

- partial eksik olasılık, cached korunan tahmin, ok tamamlanan program, archive açık program bulunmaması anlamına gelir. empty sıfır tahminli yeni program, offline kaynağın doğrulanamaması anlamına gelir. Son iki durumda uyarılı yayın ardından health adımı bilerek hata verir. Sağlam arşiv yoksa ya da testler geçmezse yayın yapılmaz.
- Eksik tahminde kullanıcı sabit tekli seçebilir. Bu seçimlere yapay olasılık verilmez. Kalan maçlar bağımsızlık varsayımıyla en yüksek toplam kapsama için değerlendirilir. Tüm maçlar eksikse otomatik öneri kapalıdır. Kolon bedeli 10 TL ve tek kupon sınırı 2.500 kolondur. Bu hesap kârlılığı ölçmez.
- Programın ilk açılışta yüklenmesi gerekir. Yeni tahminler yayımlandığında açık sayfayı yenileyin. Kaynak erişimi kesildiğinde son kayıt güncelmiş gibi yorumlanmamalıdır.

## Yerel sınama

Python 3.11+, Node.js 20+, curl ve Europe/Istanbul saat dilimi verisi gerekir. Testler ek Python paketi istemez. Çalışmayı ayrı bir kopyada yapın. update.py gerçek kaynakları okur ve yerel program.json dosyasını günceller.

```sh
python3 test.py
TOTO_ROOT=1 python3 update.py
TOTO_ROOT=1 python3 update.py --check
python3 -m http.server 8000 --bind 127.0.0.1
```
