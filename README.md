# On Beş • Spor Toto sitesi

Ana analiz deposunda değişiklik gerekmez. Bu paket bağımsız bir GitHub Pages sitesi olarak çalışır. Resmî Spor Toto sitesiyle bağlantısı yoktur.

## İlk kurulum

1. ZIP'i açın. [GitHub'da yeni depo](https://github.com/new) ekranında sahip olarak anilaydis2-a11y, ad olarak spor-toto seçin. Public seçip Create repository ile oluşturun. Aşağıdaki adresler bu adlara göredir.
2. Boş depoda **uploading an existing file** bağlantısını açın. Mevcut depoda **Add file → Upload files** yolunu kullanın. ZIP'in içindeki sekiz dosyayı birlikte sürükleyin. ZIP'i veya üst klasörü yüklemeyin. index.html ana dizinde olmalı.
3. **Commit changes** ile main dalına kaydedin. **Settings → Pages → Build and deployment → Source** bölümünde **Deploy from a branch**, ardından **main** ve **/(root)** seçip **Save** düğmesine basın.
4. **Actions** sekmesinde Pages yayını tamamlanınca [ana sayfayı](https://anilaydis2-a11y.github.io/spor-toto/) açın. İlk açılışta program boştur. [Arşiv örneğinde](https://anilaydis2-a11y.github.io/spor-toto/?demo) 19 Aralık 2026 kaynak dosyasından seçilen ilk 15 maç görünür. Bunlar deneme maçlarıdır. Resmî bülten değildir.
5. Aşağıdaki adımlarla ilk gerçek haftayı yayımlayın. API anahtarı, sunucu veya yeni bir zamanlanmış görev gerekmez.

## Her hafta

1. Resmî Spor Toto programını açın. [Program düzenleyicisinde](https://anilaydis2-a11y.github.io/spor-toto/editor.html) ilk maçın tarihini seçip **Maçları getir** düğmesine basın.
2. Takımları ev sahibi ve deplasman sırasıyla kontrol edin. Bülten sırasına göre maçlara tıklayın. Gün değiştirince eklenen satırlar korunur. Sayfayı yenilemek taslağı siler.
3. Kaynak henüz oluşmadıysa metin kutusuna elle satır ekleyin. Örnek satır aşağıdadır. Tarih ve adları daha sonra kaynakla karşılaştırın. Yanlış satırı kutuda silip düzeltebilirsiniz.

   `2026-12-19;Konyaspor;Eyupspor`

4. Başlığı koruyun. 15 farklı maçı ve sıralarını kontrol edip **program.csv indir** düğmesine basın. Düzenleyici yalnızca yerel dosya üretir. Ziyaretçiler depoyu değiştiremez.
5. spor-toto deposunda **Add file → Upload files** ile dosyayı ana dizine aynı adla yükleyin. Tarayıcı adına (1) eklediyse önce program.csv olarak düzeltin. **Commit changes** ile kaydedin. Alternatif olarak mevcut program.csv dosyasını kalem simgesiyle açıp metin kutusunun tamamını yapıştırın.
6. Yayın tamamlanınca ana sayfada tarihleri ve 1–15 sırasını kontrol edin. 15 tahmin tamamlanınca kopyalama açılır. Önceki program siz değiştirene kadar görünür. Yayından kaldırmak için yalnızca tarih;ev;deplasman başlığını bırakın.

## Veri ve sorun giderme

- Site her açılışta programdaki her farklı gün için [tahminler/main/predictions](https://github.com/anilaydis2-a11y/tahminler/tree/main/predictions) dizininden YYYY-MM-DD.json okur. Günlük analiz yenilendiğinde sayfayı yenileyin. GitHub önbelleği kısa süre gecikmeye neden olabilir.
- fixture.date, fixture.home ve fixture.away eşleştirilir. Büyük/küçük harf, aksan ve boşluk farkları tolere edilir. Takma adlar otomatik çevrilmez. Örneğin kaynaktaki Buyuksehyr adı yerine farklı bir kulüp adı yazılırsa eşleşme olmayabilir.
- prediction["1x2"] içindeki 1, X ve 2 olasılıklarının en büyüğü seçilir. Yüzdeler gösterimde yuvarlanır. En yüksek iki değer eşitse, veri geçersizse veya maç birden çok kayıtla eşleşirse seçim yapılmaz.
- Analiz bekleniyorsa tarih ve takım adlarını günlük dosyayla karşılaştırın. Kaynağın kapsamadığı maçlar boş kalır. İleri tarihli analizler henüz üretilmemişse 15 maçın tamamı kupon kapanmadan hazır olmayabilir. Site maç öncesi tahminleri ayrıca dondurmaz.
- Kaynak okunamadı uyarısında ilgili günlük dosyanın main dalında herkese açık olduğunu kontrol edin. Özel erişim anahtarlarını site dosyalarına koymayın.
- Yerel test için dosyaların olduğu klasörde python -m http.server 8000 çalıştırıp http://localhost:8000/?demo açın. Dosyaya çift tıklamak veri okumayı engelleyebilir.

## Dosyalar

| Dosya | Görevi |
|---|---|
| index.html | Mobil uyumlu tahmin sayfası ve stiller |
| app.js | Günlük veriyi okuma, doğrulama, eşleştirme ve tek seçim |
| ayarlar.json | Kaynak depo adresi |
| program.csv | Her hafta değiştirilecek liste |
| editor.html ve editor.js | Program hazırlama ve indirme |
| ornek.csv | Ayrı arşiv örneği |
| README.md | Bu kılavuz |
