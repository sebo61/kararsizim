# Kararsızım — Proje Planı (Claude Code için)

> Bu dosya projenin tek doğruluk kaynağıdır. Claude Code her oturumda bu dosyayı okur.
> Çalışma kuralı: **Her seferinde yalnızca bir faz yapılır.** Kullanıcı "Faz X'e başla" demeden sonraki faza geçme.
> Her fazın sonunda: testleri çalıştır, ne yaptığını Türkçe ve kısa özetle, "Bitti mi?" kontrol listesini işaretle.

---

## 1. Proje özeti

**Kararsızım**, kullanıcıların kararsız kaldıkları konularda diğer kullanıcılara anket açarak danıştığı bir web uygulamasıdır.

- Örnek soru: "Bugün sinemaya mı gitsem, restorana mı?"
- Her ankette **en az 2, en fazla 5 seçenek** olur.
- **Takip (follow) sistemi yoktur.** Herkes platformdaki tüm anketleri görür.
- **Üye olmayan ziyaretçiler** anketleri görüntüleyebilir ve **oy verebilir**.
- **Anket oluşturmak için üyelik zorunludur.**
- Kayıt: **e-posta + kullanıcı adı + parola**. Anketlerde **kullanıcı adı görünür**, e-posta **asla** görünmez.
- Hedef: **çalışan bir prototip**. Karmaşık teknolojilerden kaçın, sade tut.

Arayüz dili: **Türkçe**. Kod, değişken ve dosya adları: **İngilizce**. Kod yorumları: Türkçe olabilir.

---

## 2. Teknoloji yığını

| Katman | Seçim | Not |
|---|---|---|
| Dil | Python 3.13 | `.python-version` dosyasıyla sabitle |
| Framework | Django 5.x | Hazır auth, admin, ORM, form, CSRF |
| Veritabanı | Supabase (PostgreSQL) | Yalnızca **Postgres olarak** kullanılır. Supabase Auth / supabase-py **kullanılmaz** |
| Lokal geliştirme DB | SQLite (opsiyonel) | `DATABASE_URL` yoksa SQLite'a düşer |
| Frontend | Django şablonları + saf HTML, CSS, JavaScript | Framework yok, build adımı yok |
| Deployment | Vercel (Python runtime, Django zero-config) | Bkz. Faz 6 |

**Kullanılacak paketler (requirements.txt) — bunların dışına çıkma, gerekirse önce sor:**

```
Django>=5.1,<6
psycopg[binary]>=3.2
dj-database-url>=2.2
python-dotenv>=1.0
```

**Kullanılmayacaklar:** React/Vue/Tailwind build, Django REST Framework, Celery, Redis, Docker, Supabase JS/Python istemcisi, Supabase Auth. Gerekçe: prototip için gereksiz karmaşıklık.

### 2.1 Neden Supabase Auth değil, Django auth?
Django'nun kendi kullanıcı sistemi (parola hash'leme, oturum, CSRF, admin) hazır ve tek yerde çalışır. Supabase Auth eklemek iki ayrı kimlik sistemi demek. Supabase'i yalnızca **yönetilen PostgreSQL** olarak kullanıyoruz.

---

## 3. Proje yapısı (hedef)

```
kararsizim/
├── CLAUDE.md                 # kısa yönlendirme: docs/kararsizim-proje.md'yi oku
├── docs/kararsizim-proje.md  # bu dosya
├── manage.py
├── requirements.txt
├── .python-version           # 3.13
├── .env.example              # örnek ortam değişkenleri (gerçek değer YOK)
├── .gitignore                # .env, db.sqlite3, staticfiles/, __pycache__/, .venv/
├── config/                   # Django proje ayarları
│   ├── settings.py
│   ├── urls.py
│   ├── wsgi.py
│   └── asgi.py
├── accounts/                 # kullanıcı modeli, kayıt, giriş, çıkış
│   ├── models.py
│   ├── forms.py
│   ├── backends.py           # e-posta ile giriş
│   ├── views.py
│   ├── urls.py
│   └── tests.py
├── polls/                    # anket, seçenek, oy
│   ├── models.py
│   ├── forms.py
│   ├── views.py
│   ├── urls.py
│   ├── utils.py              # anonim oy çerezi vb.
│   ├── admin.py
│   └── tests.py
├── templates/
│   ├── base.html
│   ├── accounts/  (login.html, register.html)
│   └── polls/     (list.html, detail.html, create.html, _poll_card.html, _results.html)
└── static/
    ├── css/main.css
    └── js/
        ├── create-poll.js    # seçenek ekle/çıkar
        └── vote.js           # fetch ile oy verme
```

---

## 4. Veri modeli

### 4.1 `accounts.User` (özel kullanıcı modeli — ilk migration'dan ÖNCE oluşturulmalı)

`AbstractUser`'dan türet.

| Alan | Tip | Kural |
|---|---|---|
| `username` | CharField(30) | Benzersiz, **büyük/küçük harf duyarsız benzersiz** (`Lower("username")` üzerinde UniqueConstraint). Regex: `^[a-zA-Z0-9_.]{3,30}$` |
| `email` | EmailField | **Benzersiz**, zorunlu, küçük harfe çevrilerek kaydedilir |
| `password` | (Django) | Django'nun varsayılan parola doğrulayıcıları açık kalsın |

- `AUTH_USER_MODEL = "accounts.User"`
- Giriş **e-posta + parola** ile yapılır → `accounts/backends.py` içinde `EmailBackend`. `AUTHENTICATION_BACKENDS` listesine ekle.
- Rezerve kullanıcı adları reddedilir: `admin, root, kararsizim, destek, support, moderator, null, undefined`.

### 4.2 `polls.Poll`

| Alan | Tip | Kural |
|---|---|---|
| `author` | FK → User, `on_delete=CASCADE`, `related_name="polls"` | Zorunlu |
| `question` | CharField(140) | Zorunlu, boşluk temizlenir, min 5 karakter |
| `description` | TextField(max 500) | Opsiyonel |
| `created_at` | DateTimeField(auto_now_add) | İndeksli |
| `is_active` | BooleanField(default=True) | Admin gizleyebilsin diye |

- `Meta.ordering = ["-created_at"]`
- Yardımcı: `total_votes` (annotate ile hesapla, alan olarak tutma).

### 4.3 `polls.Choice`

| Alan | Tip | Kural |
|---|---|---|
| `poll` | FK → Poll, `CASCADE`, `related_name="choices"` | |
| `text` | CharField(80) | Zorunlu, min 1 karakter |
| `order` | PositiveSmallIntegerField | 0–4 |

- `UniqueConstraint(poll, order)`
- Seçenek sayısı kuralı (2–5) **formda ve view'da** doğrulanır. Aynı ankette **aynı metinli iki seçenek** olamaz (büyük/küçük harf duyarsız).

### 4.4 `polls.Vote`

| Alan | Tip | Kural |
|---|---|---|
| `poll` | FK → Poll, `CASCADE`, `related_name="votes"` | |
| `choice` | FK → Choice, `CASCADE`, `related_name="votes"` | Seçenek bu ankete ait olmalı (view'da kontrol) |
| `user` | FK → User, `null=True`, `anonymize_votes` (SET_NULL benzeri) | Üye oyu. Üye silinince oy korunur: `user` boşalır ve aynı UPDATE'te rastgele bir `voter_token` yazılır (aşağıdaki CheckConstraint bozulmasın diye) |
| `voter_token` | CharField(64), `null=True`, `db_index=True` | Anonim oy: çerezdeki UUID'nin SHA-256 hash'i |
| `created_at` | DateTimeField(auto_now_add) | |

**Kısıtlar (veritabanı seviyesinde):**
- `UniqueConstraint(fields=["poll", "user"], condition=Q(user__isnull=False), name="one_vote_per_user")`
- `UniqueConstraint(fields=["poll", "voter_token"], condition=Q(voter_token__isnull=False), name="one_vote_per_token")`
- `CheckConstraint`: `user` ya da `voter_token` dolu olmalı.

### 4.5 Ürün kararları (prototip için sabitlendi, sonra değişebilir)

1. **Oy bir kez verilir, değiştirilemez.** (Değiştirme sonraki fazlarda.)
2. **Sonuçlar oy verdikten sonra** gösterilir. Oy vermeden önce yalnızca toplam oy sayısı görünür. Anketin sahibi sonuçları her zaman görür.
3. **Anket sahibi kendi anketine oy verebilir.** Sahip henüz oy vermediyse detay sayfasında sonuçlar **ve** oy butonları birlikte görünür.
4. **Anket düzenlenemez**, yalnızca sahibi tarafından **silinebilir** (oy gelmiş anketi düzenlemek sonuçları bozar).
5. Anketlerin bitiş süresi yok (sonraki fazlarda).
6. Anonim oy verip sonra kayıt olan kişi aynı ankete üye olarak tekrar oy verebilir (prototip için kabul edildi; çerez oyu hesaba bağlanmaz).
7. `/u/<username>/` büyük/küçük harf duyarsız eşleşir; kullanıcı adı kayıttaki haliyle gösterilir.
8. Üye hesabı silinirse başka anketlere verdiği oylar sonuçlarda kalır, ama kimseye bağlı olmaz (anonimleşir). Kendi anketleri ve onlara gelen oylar silinir.

---

## 5. Anonim oy mantığı (önemli — dikkatle uygula)

Üye olmayanların tekrar tekrar oy vermesini **tamamen** engellemek mümkün değil (çerez silinebilir, gizli sekme açılabilir). Prototip için hedef: **makul engel**, kusursuz güvenlik değil.

1. Ziyaretçi ilk oy verdiğinde `kv_voter` adında bir çerez oluştur:
   - Değer: `uuid4().hex`, Django `signing` ile imzalı (`set_signed_cookie`, salt: `"kararsizim.voter"`).
   - `max_age = 365 gün`, `httponly=True`, `samesite="Lax"`, `secure = not DEBUG`.
2. Veritabanına **çerezin kendisini değil**, `sha256(uuid).hexdigest()` değerini `voter_token` olarak yaz.
3. Giriş yapmış kullanıcı için `user` alanını doldur, `voter_token` boş kalsın.
4. Oy eklerken `transaction.atomic()` + `IntegrityError` yakala → "Bu ankete zaten oy verdiniz." mesajı.
5. Kullanıcı "oy verdi mi?" bilgisi: üyeyse `user` ile, değilse çerezdeki token'ın hash'i ile sorgula.

**Bilinçli olarak yapılmayanlar:** IP kaydı (KVKK yükü), tarayıcı parmak izi. Faz 7'de basit hız sınırı (rate limit) eklenecek.

---

## 6. Sayfalar ve URL'ler

| URL | View | Erişim | Açıklama |
|---|---|---|---|
| `/` | `poll_list` | Herkes | Anket akışı, en yeni üstte, sayfa başı 20 (Django `Paginator`) |
| `/anket/<int:pk>/` | `poll_detail` | Herkes | Soru, seçenekler, oy formu veya sonuçlar |
| `/anket/<int:pk>/oy/` | `vote` | Herkes, **yalnızca POST** | Oy kaydeder. `fetch` isteğine JSON, normal form isteğine redirect döner |
| `/anket/yeni/` | `poll_create` | **Giriş zorunlu** (`login_required`) | Anket oluşturma |
| `/anket/<int:pk>/sil/` | `poll_delete` | Yalnızca sahibi, POST | Onaylı silme |
| `/u/<username>/` | `user_polls` | Herkes | Bir kullanıcının anketleri (takip yok, sadece liste) |
| `/kayit/` | `register` | Giriş yapmamış | Kayıt; başarılıysa otomatik giriş + ana sayfa |
| `/giris/` | Django `LoginView` (özelleştirilmiş form) | Giriş yapmamış | E-posta + parola |
| `/cikis/` | Django `LogoutView` | Giriş yapmış, **POST** | |
| `/admin/` | Django admin | Superuser | Anket gizleme/silme |

- Giriş yapmamış kullanıcı "Anket oluştur"a basarsa `/giris/?next=/anket/yeni/` adresine gider; girişten sonra geri döner.
- 404 ve 500 için basit, markaya uygun şablonlar.

### 6.1 Oy verme akışı (progressive enhancement)
- Oy formu **JavaScript olmadan da çalışan** normal bir `<form method="post">`'dur.
- `vote.js` formu yakalar, `fetch` ile gönderir (CSRF token header'ı ile), dönen JSON ile sonuç çubuklarını animasyonlu gösterir.
- JSON yanıt biçimi:
```json
{
  "ok": true,
  "total": 42,
  "voted_choice_id": 7,
  "results": [{"id": 7, "text": "Sinema", "votes": 25, "percent": 59.5}]
}
```
- Hata: `{"ok": false, "error": "Bu ankete zaten oy verdiniz."}` ve uygun HTTP kodu (400/409).

---

## 7. Arayüz rehberi

**Hedef his:** Gençlere hitap eden, enerjik ama temiz. Açık arka plan, canlı renk vurguları, bol boşluk, yuvarlak köşeler. Kalabalık değil.

### 7.1 Renk paleti (CSS değişkenleri olarak `:root` içinde)

```css
:root {
  --bg: #FAF8FF;            /* çok açık lila-beyaz arka plan */
  --surface: #FFFFFF;       /* kartlar */
  --text: #1E1B2E;          /* ana metin */
  --text-muted: #6B6880;
  --border: #ECE8F7;

  --primary: #7B5CFF;       /* canlı mor — ana buton, linkler */
  --primary-soft: #EFEAFF;  /* mor tonu, arka plan vurgusu */

  /* Seçenek renkleri — her seçenek sırasına göre bir renk alır */
  --c1: #FF5C8A;  --c1-soft: #FFE8EF;   /* pembe */
  --c2: #FFB224;  --c2-soft: #FFF4DD;   /* sarı-turuncu */
  --c3: #19C59A;  --c3-soft: #DDF8F0;   /* nane yeşili */
  --c4: #3BA4FF;  --c4-soft: #E2F1FF;   /* gök mavisi */
  --c5: #9B5CFF;  --c5-soft: #F0E8FF;   /* mor */

  --radius: 18px;
  --radius-sm: 12px;
  --shadow: 0 6px 24px rgba(123, 92, 255, 0.08);
}
```

"Renklerle üstüne ton koyulmuş" ifadesinin karşılığı: düz beyaz yerine **soft tonlu yüzeyler** (`--*-soft`), oylanan seçeneğin arka planı kendi rengine boyanır, sonuç çubukları seçenek rengindedir.

### 7.2 Tipografi
- Font: **Plus Jakarta Sans** (Google Fonts, ağırlıklar 400/600/800). Yedek: `system-ui, sans-serif`.
- Soru başlıkları kalın (800), büyük; gövde 16px, satır yüksekliği 1.5.

### 7.3 Bileşenler
- **Üst bar:** Sol: logo "kararsızım" (küçük harf, kalın, mor; "ı" harfinin noktası yerine küçük renkli bir daire olabilir). Sağ: giriş yapılmışsa `@kullaniciadi` + "Anket oluştur" butonu + çıkış; değilse "Giriş" + "Kayıt ol".
- **Anket kartı (`_poll_card.html`):** Soru, `@kullaniciadi · 2 saat önce` (Django `timesince`), toplam oy rozeti, "Oy ver →" ya da "Sonuçları gör →".
- **Seçenek butonları:** Tam genişlik, yuvarlak, soft renk arka planlı, solda renkli nokta. Hover'da hafif yukarı kalkma (`transform: translateY(-2px)`).
- **Sonuç çubukları:** Seçenek renginde dolan bar, yüzde + oy sayısı; oy verdiğiniz seçeneğin yanında "✓ Senin seçimin". Dolma animasyonu CSS `transition: width .6s ease`.
- **Boş durum:** "Henüz anket yok. İlk kararsızlığı sen paylaş!" + buton.
- **Mesajlar:** Django `messages` framework'ü, üstte kapanabilir renkli kutular.

### 7.4 Genel kurallar
- **Mobil öncelikli.** Maks içerik genişliği 640px, ortalanmış. Kartlar tek sütun.
- Erişilebilirlik: metin/arka plan kontrastı WCAG AA; tüm butonlar klavyeyle kullanılabilir; `:focus-visible` görünür; form alanlarında `<label>`.
- Sadece bir CSS dosyası (`main.css`), sadece gerektiği kadar JS. jQuery yok.
- `prefers-reduced-motion` açıksa animasyonları kapat.

---

## 8. Ayarlar ve ortam değişkenleri

`.env.example`:
```
DJANGO_SECRET_KEY=degistir-beni
DJANGO_DEBUG=True
DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1
DJANGO_CSRF_TRUSTED_ORIGINS=http://localhost:8000
# Boş bırakılırsa lokal SQLite kullanılır
DATABASE_URL=
```

`settings.py` kuralları:
- Tüm gizli değerler ortam değişkeninden okunur (`python-dotenv` yalnızca lokal için `.env` yükler).
- `LANGUAGE_CODE = "tr"`, `TIME_ZONE = "Europe/Istanbul"`, `USE_TZ = True`.
- `STATIC_URL = "/static/"`, `STATICFILES_DIRS = [BASE_DIR / "static"]`, `STATIC_ROOT = BASE_DIR / "staticfiles"`.
- Veritabanı:
```python
DATABASES = {
    "default": dj_database_url.config(
        default=f"sqlite:///{BASE_DIR / 'db.sqlite3'}",
        conn_max_age=0,          # serverless: kalıcı bağlantı tutma
        ssl_require=bool(os.getenv("DATABASE_URL")),
    )
}
if DATABASES["default"]["ENGINE"].endswith("postgresql"):
    # Supabase transaction pooler (6543) server-side cursor desteklemez
    DATABASES["default"]["DISABLE_SERVER_SIDE_CURSORS"] = True
```
- Production (`DEBUG=False`) iken: `SESSION_COOKIE_SECURE`, `CSRF_COOKIE_SECURE`, `SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")`.
- `.env` dosyası **asla** commit edilmez. Gerçek parola veya bağlantı adresini koda, bu dosyaya ya da sohbete yazma.

---

## 9. Fazlar

Her faz bağımsız teslim edilebilir. Her fazın sonunda `python manage.py test` geçmeli ve `python manage.py runserver` ile manuel denenebilir olmalı.

### Faz 0 — İskelet
**Amaç:** Boş ama çalışan Django projesi.
- Sanal ortam talimatı (`python -m venv .venv`), `requirements.txt`, `.gitignore`, `.env.example`, `.python-version`.
- `config` projesi, `accounts` ve `polls` uygulamaları.
- **Özel `User` modelini migration'dan önce** oluştur (bölüm 4.1). Sonra `makemigrations` + `migrate` (SQLite).
- `base.html` (üst bar iskeleti), `main.css` içinde renk değişkenleri ve temel tipografi.
- Ana sayfa "Kararsızım çalışıyor" göstersin.

**Bitti mi?** ☑ `runserver` açılıyor ☑ admin'e superuser ile girilebiliyor ☑ `AUTH_USER_MODEL` ayarlı ☑ `.env` gitignore'da

### Faz 1 — Üyelik
**Amaç:** Kayıt, giriş, çıkış.
- `RegisterForm`: kullanıcı adı, e-posta, parola, parola tekrar. Bölüm 4.1 kuralları, Türkçe hata mesajları.
- `EmailBackend` ile e-posta + parola girişi.
- Kayıt sonrası otomatik giriş, ana sayfaya yönlendirme, "Hoş geldin @kullaniciadi" mesajı.
- Çıkış POST ile.
- Testler: geçerli kayıt; aynı e-posta (farklı harf büyüklüğüyle de) reddedilir; aynı kullanıcı adı (`Ali` / `ali`) reddedilir; geçersiz kullanıcı adı reddedilir; e-postayla giriş çalışır; e-posta hiçbir sayfa HTML'inde görünmez.

**Bitti mi?** ☑ kayıt ☑ giriş ☑ çıkış ☑ testler yeşil

### Faz 2 — Anket oluşturma
**Amaç:** Üyeler anket açabilsin.
- `Poll`, `Choice` modelleri + migration + admin kaydı (admin'de inline seçenekler).
- `/anket/yeni/`: soru, açıklama (opsiyonel), seçenekler.
- Seçenek alanları için Django **formset** (`min_num=2`, `max_num=5`, `validate_min/max=True`) **veya** aynı ada sahip çoklu input + elle doğrulama — daha sade olanı seç ve gerekçesini yaz.
- `create-poll.js`: "+ Seçenek ekle" (5'te devre dışı), her satırda "×" kaldır (2'de devre dışı). JS kapalıysa 5 boş alan gösterilsin, boşlar yok sayılsın.
- Kayıt tek `transaction.atomic()` içinde. Başarılıysa anket detayına yönlendir.
- Testler: anonim kullanıcı `/anket/yeni/`'ye gidemez; 1 seçenek reddedilir; 6 seçenek reddedilir; tekrarlanan seçenek reddedilir; geçerli anket oluşur.

**Seçim (Faz 2):** Formset yerine **aynı ada sahip çoklu input** (`name="choices"`) + `polls/forms.py` içindeki `ChoiceListField`. Gerekçe: formset'in yönetim formu (`TOTAL_FORMS`) ve satır başına indeksli adlar JS'te satır eklenip kaldırıldıkça yeniden numaralandırılmak zorunda; aynı adlı input'larda JS yalnızca satır ekler/siler. Doğrulama (boşları atma, 2–5, en fazla 80 karakter, büyük/küçük harf duyarsız tekrar — Türkçe "İ" dahil) tek alanda toplanır ve hatalar seçeneklerin altında görünür. Anket detay sayfası (`/anket/<pk>/`) bu fazda yalnızca soru ve seçenekleri gösterir; oylama Faz 3'te.

**Bitti mi?** ☑ form çalışıyor ☑ 2–5 kuralı hem JS'te hem sunucuda ☑ testler yeşil

### Faz 3 — Akış, detay ve oylama
**Amaç:** Ürünün kalbi.
- `Vote` modeli + kısıtlar (bölüm 4.4) + migration.
- `/` akışı: anket kartları, sayfalama, `annotate(total_votes=Count("votes"))`, N+1 sorgudan kaçın (`select_related("author")`).
- `/anket/<pk>/`: oy vermediyse seçenek butonları; verdiyse veya sahibi ise sonuçlar (bölüm 4.5).
- `/anket/<pk>/oy/`: bölüm 5 ve 6.1'e göre. Seçeneğin o ankete ait olduğunu doğrula. `is_active=False` ankete oy verilemez.
- `vote.js`: fetch + CSRF + sonuç çubuğu animasyonu; hata mesajını kullanıcıya göster.
- `/u/<username>/` sayfası.
- Anket silme (yalnızca sahibi, onay sayfası/diyalogu, POST).
- Testler: anonim oy verir ve çerez oluşur; aynı çerezle ikinci oy reddedilir; üye ikinci kez oy veremez; başka anketin seçeneğiyle oy reddedilir; yüzde hesapları doğru (0 oyda bölme hatası yok); başkası anketi silemez.

**Notlar (Faz 3):** Sayfalama parametresi `?sayfa=`. Başkasının anketini silme denemesi 404 döner. `annotate(Count)` içeren sorgularda Django `Meta.ordering`'i uygulamadığı için akış sırası view'da açıkça verilir. `vote.js` `Accept: application/json` başlığıyla JSON ister; başlık yoksa view redirect + mesaj döner.

**Bitti mi?** ☑ anonim oy ☑ üye oyu ☑ tekrar oy engeli ☑ JS'li ve JS'siz akış çalışıyor ☑ testler yeşil

### Faz 4 — Arayüz cilası
**Amaç:** Bölüm 7'deki görünümü tam uygulamak.
- Renk paleti, kart tasarımı, seçenek renkleri (`--c1`…`--c5`, seçenek sırasına göre).
- Boş durumlar, 404/500 sayfaları, mesaj kutuları, `timesince` Türkçe.
- Mobil (375px) ve masaüstü kontrolü; klavye ile gezinme; `prefers-reduced-motion`.
- Favicon (basit SVG) ve `<meta>` açıklaması, Open Graph başlığı (anket paylaşılınca soru görünsün).

**Notlar (Faz 4):** Paletteki `--primary` (#7B5CFF) beyaz üstünde 4,36, `--primary-soft` üstünde 3,71 kontrast verip normal metinde AA'yı geçmediği için metin, bağlantı ve buton zemininde `--primary-strong` (#6A4BEF; 5,43 / 4,63) kullanılır; `--primary` logo, odak çerçevesi ve süslemelerde kalır. Form alanı kenarları `--input-border` (#8E87AE, 3:1) ile görünür hâle getirildi. Seçenek renkleri yalnızca nokta/çubuk gibi süslemede; yüzde ve oy sayısı her zaman metin olarak da yazılı. Zaman ifadesi `polls/templatetags/kararsizim.py` içindeki `ago` süzgeciyle: bir dakikadan kısa sürede "az önce", sonra yalnızca en büyük birim ("2 saat önce"), `<time datetime>` öğesi içinde. 500 sayfası `base.html`'i genişletmez (hata anında bağlam/veritabanı güvenilmez). Mesaj kutularının kapatma düğmesi JS ile görünür olur (`messages.js`); kapanınca odak içeriğe taşınır. JS'li oydan sonra odak sonuçlara taşınır. Sayfa başında "İçeriğe geç" bağlantısı var.

**Bitti mi?** ☑ mobilde düzgün ☑ kontrast AA ☑ klavyeyle tüm akış yapılabiliyor

### Faz 5 — Supabase'e geçiş
**Amaç:** Lokal SQLite yerine Supabase Postgres.
- Kullanıcı Supabase'de proje açar, **Connect** ekranından bağlantı adresini alır.
  - Uygulama (Vercel) için: **Transaction pooler, port 6543**.
  - `migrate` çalıştırmak için: **Session pooler (5432)** veya direct bağlantı — transaction modunda bazı migration işlemleri sorun çıkarabilir.
- `DATABASE_URL` ile bağlan, `migrate` çalıştır, `createsuperuser`.
- **Güvenlik:** Supabase, `public` şemadaki tabloları otomatik olarak Data API (REST) üzerinden açar. Django tablolarımız bu API'yi kullanmıyor. İki seçenekten birini uygula ve kullanıcıya hangisini seçtiğini söyle:
  1. Supabase panelinde Data API'yi kapat, **veya**
  2. Tüm tablolarda RLS'yi aç ve hiç policy tanımlama (bir migration ile: `ALTER TABLE ... ENABLE ROW LEVEL SECURITY;`). Django, tablo sahibi rolle bağlandığı için etkilenmez.
- Supabase panelindeki "Advisors" uyarılarını kontrol et.

**Notlar (Faz 5):**
- Seçilen önlem **2. seçenek (RLS açık, policy yok)**. Tek seferlik migration yerine `polls/db.py:enable_rls` her `migrate` sonunda `post_migrate` sinyaliyle çalışır; `public` şemada RLS'si kapalı tablo kalırsa açar, böylece sonradan eklenen tablolar da kapsanır. SQLite'ta hiçbir şey yapmaz. Doğrulama: publishable key ile `/rest/v1/<tablo>` okuma `[]`, yazma 401 döndü.
- Supabase'in direct adresi (`db.<ref>.supabase.co`) yalnızca IPv6; IPv6'sı olmayan ağlardan zaman aşımına uğrar. Lokal geliştirme ve `migrate` için **Session pooler (5432)** kullanılır, kullanıcı adı `postgres.<proje-ref>` biçimindedir.
- Parolada `# @ : / ?` gibi karakterler varsa URL'de yüzde-kodlanmalıdır (`#` → `%23`).
- psycopg 3'ün otomatik prepared statement'ı transaction pooler'da (6543) desteklenmediği için Postgres'te `OPTIONS["prepare_threshold"] = None`.
- Advisors: yalnızca INFO düzeyinde "RLS Enabled No Policy" (bilerek) ve yeni veritabanında "Unused Index".

**Bitti mi?** ☑ lokal uygulama Supabase'e bağlı çalışıyor ☑ migration'lar uygulandı ☑ Data API/RLS önlemi alındı

### Faz 6 — Vercel'e deployment
**Amaç:** Canlı prototip.
- Vercel, `manage.py` dosyasını görünce Django'yu tanır (zero-config). Önce Vercel'in güncel Django dokümanını kontrol et; `vercel.json` gerekmiyorsa ekleme.
- `STATIC_ROOT` ayarlı olduğu için `collectstatic` build sırasında çalışır ve statik dosyalar Vercel CDN'den sunulur — bunu doğrula.
- Vercel ortam değişkenleri: `DJANGO_SECRET_KEY` (yeni, güçlü), `DJANGO_DEBUG=False`, `DJANGO_ALLOWED_HOSTS=.vercel.app,<alan-adı>`, `DJANGO_CSRF_TRUSTED_ORIGINS=https://<proje>.vercel.app`, `DATABASE_URL` (transaction pooler 6543).
- **Migration'ları build sırasında çalıştırma.** Lokalden, Supabase'e karşı elle çalıştır (Faz 5).
- Canlı sitede test: kayıt, giriş, anket oluştur, gizli sekmede anonim oy, çerezle tekrar oy engeli, CSRF hatası olmaması.
- Not: Serverless ortamda ilk istek yavaş olabilir (cold start). Prototip için kabul edilebilir.

**Notlar (Faz 6):**
- Canlı adres: **https://kararsizim-lac.vercel.app** (Vercel projesi `kararsizim`; `kararsizim.vercel.app` dolu olduğu için Vercel `-lac` ekini verdi). `vercel.json` yok; Django `manage.py` ile tanındı, `collectstatic` build'de çalıştı, `/static/` Vercel CDN'den (`X-Vercel-Cache: HIT`) geliyor. Kodda değişiklik gerekmedi.
- İlk deploy'lar Vercel CLI ile lokalden yapıldı (`npx vercel@latest deploy --prod`). Sonradan proje GitHub `sebo61/kararsizim` deposuna bağlandı: `main`'e push canlıya otomatik deploy eder. Migration'lar yine elle çalıştırılır. `.vercelignore` `.env*`, `db.sqlite3`, `.venv`, `staticfiles` ve `docs`'u yüklemeden hariç tutar.
- Ortam değişkenleri yalnızca **Production** ortamında: `DJANGO_SECRET_KEY` (yeni, rastgele), `DJANGO_DEBUG=False`, `DJANGO_ALLOWED_HOSTS=.vercel.app`, `DJANGO_CSRF_TRUSTED_ORIGINS=https://kararsizim-lac.vercel.app`, `DATABASE_URL` (Session pooler adresinin 6543 portlu hâli = transaction pooler). Gizli değerler `.env`'den doğrudan CLI'ye aktarıldı. Özel alan adı eklenirse `ALLOWED_HOSTS` ve `CSRF_TRUSTED_ORIGINS` güncellenmeli.
- Canlı test: kayıt, giriş, anket oluşturma (kullanıcı); anonim oy 200 + JSON, aynı çerezle ikinci oy 409; kendi origin'den form POST'u 403 değil, yabancı origin'den 403; 404 sayfası özel şablonla (DEBUG kapalı).

**Bitti mi?** ☑ canlı URL çalışıyor ☑ statik dosyalar yükleniyor ☑ DEBUG kapalı ☑ uçtan uca akış canlıda test edildi

### Faz 7 — Sonraki adımlar (prototipten sonra, ayrı ayrı onaylanacak)
Her biri ayrı bir mini faz. Kullanıcı seçmeden yapma.
- **Hız sınırı:** Oy ve anket oluşturmaya basit sınır (ör. aynı kullanıcı günde en fazla 10 anket).
- **Raporlama/moderasyon:** "Bildir" butonu, admin'de bildirilen anketler listesi. (Herkese açık içerik üretiliyorsa bu erken gerekir.)
- **Anket bitiş süresi:** 1 saat / 1 gün / 1 hafta seçenekleri, süresi dolunca oylama kapanır.
- **Oy değiştirme.**
- **Akış sıralaması:** "En yeni" / "En çok oylanan" / "Henüz oy vermediklerim" sekmeleri.
- **Kategori/etiket** (yemek, eğlence, alışveriş...).
- **Paylaşım:** Anket linkini kopyala butonu, WhatsApp paylaşımı.
- ☑ **Parola sıfırlama** — yapıldı (Brevo SMTP), notlar aşağıda.

**Notlar (Faz 7 / Parola sıfırlama):**
- Django'nun hazır view'ları: `/parola-sifirla/` (istek), `/parola-sifirla/gonderildi/`, `/parola-sifirla/<uidb64>/<token>/` (yeni parola), `/parola-sifirla/tamam/`. Giriş sayfasında "Parolanı mı unuttun?" bağlantısı var.
- Bağlantı **1 saat** geçerli (`PASSWORD_RESET_TIMEOUT`) ve tek kullanımlık. Kayıtlı olmayan e-postaya da aynı "e-postanı kontrol et" sayfası gösterilir (hesap varlığı sızdırılmaz). E-posta düz metin, Türkçe.
- E-posta: `EMAIL_HOST` doluysa SMTP (TLS, 587), boşsa konsol backend'i (lokal geliştirme ve testler). Ortam değişkenleri: `EMAIL_HOST=smtp-relay.brevo.com`, `EMAIL_PORT`, `EMAIL_HOST_USER` (Brevo SMTP login), `EMAIL_HOST_PASSWORD` (SMTP anahtarı), `DEFAULT_FROM_EMAIL` (Brevo'da doğrulanmış gönderen). Vercel Production'da da tanımlı.
- Brevo'da **Authorised IPs** engellemesi kapatıldı; Vercel'in IP'leri sabit olmadığı için açık kalırsa gönderim `525 Unauthorized IP address` ile reddedilir.
- **KVKK:** Aydınlatma metni ve gizlilik sayfası, hesap silme.
- **Bot koruması:** Kayıt formuna Cloudflare Turnstile veya benzeri.

---

## 10. Kodlama kuralları

- Fonksiyon tabanlı view'lar tercih edilir (okunması daha kolay). Django'nun hazır `LoginView`/`LogoutView`'ı istisna.
- Her kullanıcı girdisi Django formlarıyla doğrulanır; şablonlarda otomatik escaping kapatılmaz (`|safe` kullanma).
- Tüm POST formlarında `{% csrf_token %}`; fetch isteklerinde `X-CSRFToken` header'ı.
- Sorgularda `select_related` / `prefetch_related` kullan; akış sayfası sabit sayıda sorguyla çalışmalı (`assertNumQueries` ile test et).
- Her yeni özellik en az bir test ile gelir.
- Küçük, anlamlı commit'ler; commit mesajları Türkçe ve kısa (ör. `Faz 1: kayıt formu ve e-posta ile giriş`).
- Emin olmadığın bir ürün kararında tahmin etme, **kullanıcıya sor**.

---

## 11. Claude Code'a örnek komutlar

Kullanıcı her fazı şöyle başlatabilir:

```
CLAUDE.md dosyasını oku. Faz 0'ı uygula. Bitince "Bitti mi?" listesini işaretle,
nasıl test edeceğimi adım adım yaz ve dur.
```

```
Faz 0 tamam. Şimdi Faz 1'e geç. Önce yapacaklarını kısaca planla, onayımı al, sonra kodla.
```

```
Faz 3'te oy verdikten sonra sonuç çubukları görünmüyor. Sorunu bul ve düzelt,
ilgili testi de ekle.
```
