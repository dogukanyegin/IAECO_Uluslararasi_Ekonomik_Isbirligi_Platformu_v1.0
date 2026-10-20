# IAECO Website v1.0 — Test Raporu

Otomatik testler `tests/test_iaeco.py` dosyasında tanımlıdır.

Test edilen: Kurumsal sayfalar ve güvenlik başlıkları; üyelik başvurusu; ilanların moderasyon öncesi gizlenmesi; ilan yayımlama ve yetkisiz erişim; başka üyenin ilanına tek ilgi bildirimi; özel iş birliği mesajlarının yalnızca ilan sahibine görünmesi; profesyonel profillerde isteğe bağlı görünürlük ve kapatma; CSRF/Origin ve HTML escape; yönetici/moderatör TOTP; kendi ilanına ilgi bildirimi reddi; karar oylamasında tek oy; blog/iletişim akışı.

**Sınır:** Otomatik testler bir penetrasyon testi veya gizli oyların bağımsız denetimi değildir. E-posta doğrulama, yedekleme, yük testi, bağımsız WCAG erişilebilirlik denetimi ve üretim hosting kurulumu hâlâ gereklidir.
