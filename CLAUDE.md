# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Kaynak doküman

Ürün kararları, veri modeli, URL'ler, arayüz rehberi ve faz planının tek doğruluk kaynağı **`docs/kararsizim-proje.md`**'dir. Her oturumun başında onu oku; bu dosya yalnızca çalışma bilgisini özetler.

Çalışma kuralları (dokümandan):
- Her seferinde yalnızca bir faz yapılır; kullanıcı "Faz X'e başla" demeden sonraki faza geçme. Tamamlanan fazlar dokümandaki "Bitti mi?" listelerinde ☑ ile işaretlidir.
- Faz sonunda: testler, kısa Türkçe özet, "Bitti mi?" listesini işaretle, testler yeşilse `main`'e Türkçe kısa mesajla commit (ör. `Faz 2: anket oluşturma formu`). Push yok.
- `requirements.txt` dışına paket ekleme (önce sor). DRF, frontend framework/build, Docker, Supabase istemcisi/Auth yok.
- Emin olmadığın ürün kararında tahmin etme, kullanıcıya sor. Arayüz Türkçe; kod ve dosya adları İngilizce.

## Komutlar

Sanal ortam `.venv` (Python 3.13). Etkinleştirmeden doğrudan çağır:

```powershell
.venv\Scripts\python manage.py runserver            # http://localhost:8000
.venv\Scripts\python manage.py test                 # tüm testler
.venv\Scripts\python manage.py test accounts        # tek uygulama
.venv\Scripts\python manage.py test accounts.tests.LoginLogoutTests.test_login_with_email   # tek test
.venv\Scripts\python manage.py makemigrations --check --dry-run   # eksik migration kontrolü
.venv\Scripts\python manage.py check
```

`.env`'de `DATABASE_URL` doluysa testler Supabase'de geçici `test_postgres` veritabanında koşar (yavaş, ~2,5 dk). Pooler bağlantıyı açık tuttuğu için test sonunda veritabanı silinemeyebilir: `--keepdb` ile çalıştırıp ardından `DROP DATABASE test_postgres WITH (FORCE)` ile temizle. Hızlı yerel koşu için `DATABASE_URL`'i geçici olarak boşalt.

Canlı site https://kararsizim-lac.vercel.app (Vercel projesi `kararsizim`, GitHub `sebo61/kararsizim` deposuna bağlı): `main`'e push canlıya otomatik deploy eder; diğer branch'ler Preview olur ama ortam değişkenleri yalnızca Production'da olduğu için açılmaz. Gerekirse lokalden de deploy edilebilir: `npx vercel@latest deploy --prod`. Ortam değişkenleri yalnızca Vercel Production'da; `DATABASE_URL` orada transaction pooler (6543). Migration build'de çalışmaz, lokalden Supabase'e karşı elle çalıştırılır. `.vercelignore` `.env*` ve `db.sqlite3`'ü yüklemeden hariç tutar.

Linter/formatter yapılandırılmamış. Browser önizlemesi için `.claude/launch.json` içinde `django` adlı yapılandırma var.

## Mimari notları

- **Ayarlar (`config/settings.py`):** Değerler ortam değişkeninden okunur, lokalde `.env` (gitignore'da; şablon `.env.example`). `DJANGO_DEBUG` varsayılanı **False**'tur ve DEBUG kapalıyken `DJANGO_SECRET_KEY` yoksa uygulama açılmaz. `DATABASE_URL` boşsa SQLite'a düşer — bunun için `dj_database_url.config()` değil `parse()` kullanılıyor, çünkü `config()` boş string'i tanımlı sayıp boş ayar döndürüyor. Postgres'te `DISABLE_SERVER_SIDE_CURSORS` ve `prepare_threshold=None` ayarlanır (Supabase transaction pooler). Lokal `.env` Supabase **Session pooler (5432)** adresini kullanır (direct adres yalnızca IPv6). Supabase Data API'ye karşı `polls/db.py` her `migrate` sonunda `public` şemadaki tüm tablolarda RLS'yi açar (policy yok) — yeni tablo eklemek için ek adım gerekmez.
- **E-posta / parola sıfırlama:** `EMAIL_HOST` doluysa SMTP (Brevo, TLS 587), boşsa konsol backend'i — testleri `EMAIL_HOST=` ile koş ki gerçek gönderim olmasın. Sıfırlama Django'nun hazır view'larıyla `accounts/urls.py`'da (`/parola-sifirla/...`), formlar `PasswordResetRequestForm`/`NewPasswordForm`, e-posta şablonları `templates/accounts/password_reset_*.txt`. Bağlantı 1 saat geçerli.
- **Kullanıcı modeli (`accounts.User`):** `AbstractUser` türevi; kullanıcı adı `Lower("username")` üzerinde büyük/küçük harf duyarsız benzersiz (DB kısıtı), e-posta `save()` içinde küçük harfe çevrilir. `RESERVED_USERNAMES` modelde tanımlı ama yalnızca `RegisterForm`'da uygulanır (model validator'ı değil), bu yüzden `createsuperuser` rezerve adlara izin verir.
- **Kimlik doğrulama:** `AUTHENTICATION_BACKENDS` = `EmailBackend` (önce) + `ModelBackend`. Site girişi `/giris/` Django `LoginView` + `EmailLoginForm`; formun `username` alanı aslında `EmailField`, bu yüzden kullanıcı adıyla site girişi form seviyesinde reddedilir. `ModelBackend` admin girişinin kullanıcı adıyla çalışması için duruyor. Birden fazla backend olduğundan `login()` çağrılarında `backend=` verilmeli (bkz. `accounts/views.py`).
- **URL'ler:** `config/urls.py` hem `accounts.urls` hem `polls.urls`'i kök (`""`) altına bağlar; Türkçe yollar (`/kayit/`, `/giris/`, `/cikis/`, `/anket/...`). URL adları (`poll_list`, `login`, `register`, `logout`) şablonlarda `{% url %}` ile kullanılır. Çıkış yalnızca POST (üst bardaki form).
- **Şablonlar:** Proje seviyesinde `templates/` (uygulama içi şablon klasörü yok). Formlar `templates/_form_fields.html` ile çizilir: etiket, yardım metni (`<auto_id>_helptext` id'si Django'nun otomatik `aria-describedby`'si ile eşleşir) ve hatalar. Sayfalar `base.html`'i genişletir.
- **Stil:** Tek dosya `static/css/main.css`; renk paleti ve seçenek renkleri (`--c1`…`--c5`) `:root` değişkenlerinde. Metin/buton için `--primary` değil `--primary-strong` kullan (AA kontrastı); `--primary` yalnızca logo, odak ve süsleme. Mobil öncelikli, içerik maks 640px; 480px altında üst bar menüsü logonun altına iner.
- **Anketler/oylar (`polls`):** Seçenekler formda aynı adlı input'lar (`name="choices"`) olarak gelir, `polls/forms.py:ChoiceListField` doğrular (formset yok). Anonim oy çerezi ve sonuç hesabı `polls/utils.py`'da: çerezde imzalı UUID, DB'de yalnızca SHA-256 hash'i (`voter_token`). Tekrar oy engeli DB kısıtlarıyla (`IntegrityError` → 409). `vote` view'ı `Accept: application/json` ile JSON, yoksa redirect döner. `Vote.user` için özel `on_delete=anonymize_votes`: üye silinince oy kalır, `user` boşalıp token atanır. Akış sorgu sayısı `assertNumQueries` ile sabit tutuluyor; `annotate` kullanan sorgularda `order_by` açıkça verilmeli.
- **Şablon yardımcıları:** Tarihler `{% load kararsizim %}` + `|ago` ile yazılır (Django `timesince` yerine). `404.html` `base.html`'i genişletir, `500.html` bağımsızdır. Sayfa başlığı/OG için `title`, `meta_description`, `og_title`, `og_description` blokları var.
- **Testler:** Her uygulamanın `tests.py` dosyasında. E-postanın hiçbir sayfa HTML'inde görünmemesi bir testle korunuyor (`EmailPrivacyTests`) — yeni sayfa eklenince bu teste ekle.
