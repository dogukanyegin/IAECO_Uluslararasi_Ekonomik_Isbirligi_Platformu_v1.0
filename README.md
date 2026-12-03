# International Autism Economic Cooperation Organisation — IAECO

**Uluslararası Otizm Ekonomik İşbirliği Teşkilatı** için çalışan, Türkçe arayüzlü, uluslararası kullanıma hazırlanmış web uygulaması (v1.0).

> **Statü:** IAECO bu aşamada planlanan, gönüllü, bağımsız ve **tescilsiz** bir sivil girişimdir. Bu yazılım herhangi bir BM kabulü, şirket/dernek kuruluşu, hukuki temsil, resmî ortaklık, finansman veya üyelik başarısı iddia etmez. NorthByte Norway Tec Ltd. ve Türkiye Otizmli Yetişkinler Meclisi'nden **ayrı** bir girişimdir.

## Modüller

| Alan | Fonksiyon |
|---|---|
| Kurumsal site | Ana sayfa, amaç, temel ilkeler, 6 program alanı, gizlilik ve iletişim |
| Üyelik | Başvuru, Argon2id parola, yönetici onayı, üye paneli, hesap güvenliği |
| İş birliği ilanları | Üyelerin girişimcilik/teknoloji/istihdam/ticaret/Ar-Ge/eğitim ilanı oluşturması, moderasyon, filtre, özel ilgi bildirimleri |
| Profesyonel üyeler ağı | İsteğe bağlı kamu profili, ülke ve uzmanlık bilgileri, üyenin kendisinin açıp kapattığı görünürlük |
| İş birliği masası | İlan sahibinin gelen ilgi mesajları, ilan durumları, gönderilen talepler |
| İç seçimler | Yönetici taslağı, aday/ seçmen listesi, açık/kapalı takvim, tek oy, sandık makbuzu, sonuç dökümü |
| İç kararlar | Üye önerileri, müzakere yorumları, kabul/ret/çekimser, asgari katılım şartı |
| Blog | Yazar/moderatör gönderileri, taslak/yayın, ziyaretçi makaleleri |
| Yönetim | Üye kabul, rol atama, ilan/öneri moderasyonu, iletişim kutusu, denetim kayıtları |
| Sunucu | SQLite WAL, FastAPI, Jinja2, Docker/Caddy HTTPS, Windows ve Linux çalıştırma |

## Windows — 5 dakikada yerel kullanım

1. Bu paketi ZIP'ten çıkarın. **Python 3.11 veya üstü** gereklidir.
2. `start_windows.bat` çalıştırın. Bağımlılıkları kurar, henüz yoksa rastgele şifreleme anahtarına sahip yerel `.env` dosyası oluşturur, uygulamayı başlatır.
3. **Yönetici hesabını açmak için** bir komut isteminde proje klasörüne gidin ve `py -3 -m iaeco.cli create-admin --name "IAECO Yönetici" --email "siz@ornek.com"` çalıştırın; güvenli parola ve Authenticator kodu kurulumu istenecektir. Anahtarları paylaşmayın.
4. `http://127.0.0.1:8080` adresini açın. Üye girişi: `/login`, yönetim: `/admin`, ilan yönetimi: `/admin/opportunities`.
5. Windows yerine macOS/Linux'ta `bash start_linux.sh` veya `python3 setup_local.py && python3 run_local.py`.

**Önemli:** `.env` dosyası, gerçek kullanıcı veritabanı ve önceden ayarlanmış bir yönetici parolası bu pakette **yoktur**. Bu bilinçli bir güvenlik tercihidir. İlk yönetici hesabını siz oluşturacaksınız.

## VPS / Ubuntu — Docker + HTTPS

1. Sunucu alan adınızın DNS A/AAAA kaydını VPS'e yönlendirin, 80/443 portlarını açın.
2. `.env.example` dosyasını `.env` olarak kopyalayın. `SITE_DOMAIN=iaeco.orneksite.org` satırını ekleyin.
3. `IAECO_SECRET` alanına `python3 -c 'import secrets;print(secrets.token_urlsafe(48))'` ile **güçlü rastgele** anahtar üretin.
4. `IAECO_SITE_URL=https://iaeco.orneksite.org`, `IAECO_ALLOWED_HOSTS=iaeco.orneksite.org`, `IAECO_COOKIE_SECURE=1` ayarlayın.
5. `mkdir -p data && sudo chown 10001:10001 data && chmod 700 data`. Üretimde bu dizin şifrelenmiş yedek ve erişim kontrolleri gerektirir.
6. `docker compose build`.
7. `docker compose run --rm web python -m iaeco.cli create-admin --name "Yönetici" --email "siz@ornek.com"` çalıştırın.
8. `docker compose up -d` ile uygulamayı başlatın. Caddy geçerli alan adı ve DNS ile otomatik HTTPS almaya çalışır.

Sunucu uygulama portunu **doğrudan internete açmayın**: Compose dosyası yalnızca Caddy'ye port açar. Güvenlik duvarı, güncelleme, yedekleme ve erişim izinlerini ayrıca kurun. Birden fazla uygulamayı aynı VPS üzerinde barındıracaksanız 80/443 için tek ters vekil (reverse proxy) kullanılması gerekir.

## İç yönetişim / oylama sınırları

Oylamalar **sadece IAECO'nun gönüllü iç işleyişi** içindir; resmî devlet seçimi, şirket genel kurulunun resmî hukukî oylaması veya bağımsız olarak denetlenmiş seçim ürünü değildir.

- Yayına alınan oylamada o an aktif olan üyeler seçmen listesi olur. Adaylar aktif üyeler arasından seçilir.
- Tek oy, sunucudaki transaction ve `participation` birincil anahtar kısıtıyla kontrol edilir.
- Oy tercihi üye ID'siyle aynı tabloda tutulmaz; bununla birlikte trafik/zaman örüntüleri ve sunucu yöneticisi güven modeli tam gizlilik vermez.
- Oylama sonuçları kapanıştan önce gösterilmez; kapanıştan sonra CSV raporu indirilebilir.
- Karar sayımı kabul–ret–çekimser üzerine kurulur. Oy makbuzu yalnızca kaydı doğrular; kişinin belirli tercihi kriptografik olarak doğrulanmaz.

## Güvenlik ve üretime alma eksikleri

Var olanlar: Argon2id, yetkili roller için TOTP 2FA, sunucu taraflı oturum, CSRF + Origin denetimi, temel brute-force sınırlamaları, rol kontrolü, HTML escape, HTTPS/Caddy kurulum seçenekleri, işlem logları, kapalı oylama sonuçları.

**Üretime açmadan önce tamamlanması gerekenler:**

- E-posta adresi doğrulama, üyelik uygunluk doğrulaması ve güvenli hesap kurtarma.
- Bütün üyeler için isteğe bağlı/gerekirse zorunlu 2FA; mümkünse WebAuthn.
- Haricî güvenlik testleri ve seçim süreçleri için bağımsız denetim.
- GDPR/KVKK kapsamına göre veri sorumlusu ve aydınlatma, üyelik/ilan veri saklama politikası, silme, düzeltme ve uluslararası veri aktarımı süreçleri.
- Otomatik **şifreli** yedekleme ve geri yükleme testi; sunucu logları ve vaka yönetimi.
- Büyüme için PostgreSQL, ayrı nesne depolama ve arkaplan görevleri.
- Gerçek ödeme, yatırım, fon transferi, yatırım tavsiyesi veya KYC modülü **yoktur**. Sözleşme/para işlemleri bu platformun dışında, mevzuata uygun yapılmalıdır.
- Site içi iş birliği mesajları sadece uygulama panelindedir; **e-posta bildirimi entegre değildir**.

## Geliştirici testleri

```bash
python -m pip install -r requirements-dev.txt
python -m pytest -q tests/
```

İlk dağıtımda gerçek kullanıcı / gerçek ortaklık / hazır yönetici kaydı bulunmaz. Dış veri servisi veya ücretli API anahtarı gerektirmez.

**Proje dosyaları:** `iaeco/app.py` (API ve sayfalar), `iaeco/db.py` (SQLite veritabanı), `iaeco/security.py` (kimlik/doğrulama), `iaeco/cli.py` (yetkili kurulum), `iaeco/templates/` (sayfalar), `iaeco/static/` (tasarım ve betikler), `tests/` (otomatik kontroller).

## Offline application-secret rotation

Stop all application workers and prevent concurrent database writes. Take a consistent, access-controlled database backup and retain the old secret separately until verification succeeds. Configure the current `IAECO_SECRET` and a fresh cryptographically random `IAECO_SECRET_NEXT` via the deployment secret manager (do not put values into command arguments or Git). Run `python -m iaeco.cli rotate-totp-key` in the same environment against the production database. All TOTP records are decrypted first and re-encrypted with AES-256-GCM under the new derived key; existing sessions are revoked. Any undecipherable record aborts the database transaction. After successful commit, change `IAECO_SECRET` to the next value, remove `IAECO_SECRET_NEXT`, restart workers and test staff login before reopening traffic. If deployment fails, restore the consistent backup and previous secret together. This is a coordinated offline operation, not an online/atomic secret-manager update. To migrate legacy records without key rotation, run `python -m iaeco.cli migrate-totp` with the current secret.
