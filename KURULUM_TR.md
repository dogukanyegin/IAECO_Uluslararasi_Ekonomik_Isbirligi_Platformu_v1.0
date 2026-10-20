# IAECO — Hızlı Kurulum Rehberi

## Windows

1. `IAECO_Website_v1.0.zip` arşivini çıkarın.
2. Python 3.11+ kurulu olmalı.
3. `start_windows.bat` dosyasını açın. Gereksinimleri kurar ve yerel `.env` hazırlar.
4. Proje klasöründe yeni bir komut satırından ilk yöneticiyi oluşturun:

   `py -3 -m iaeco.cli create-admin --name "Yönetici" --email "siz@ornek.com"`

5. Sizin belirlediğiniz güçlü parolayı girin ve verilen tek seferlik TOTP anahtarını Authenticator uygulamasına kaydedin.
6. Başlatılan web sitesini `http://127.0.0.1:8080` adresinde açın.
7. `/login` üzerinden giriş yapın, `/admin` ve `/admin/opportunities` üzerinden içerikleri yönetin.

## Linux/VPS

`README.md` içindeki Docker, HTTPS, sunucu güvenliği ve üretim öncesi kontrolleri takip edin.

**Hassas not:** ZIP içinde hazır admin şifresi, canlı kullanıcı verisi veya herhangi bir gerçek üyelik kimliği bulunmuyor. Yedekleme ve bağımsız güvenlik kontrolü olmadan gerçek üyelerin bilgilerini toplayarak siteyi internette yayımlamayın.
