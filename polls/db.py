"""Supabase'e özel veritabanı önlemleri."""

from django.db import connections

# Supabase, "public" şemadaki her tabloyu Data API (REST) üzerinden anon/authenticated
# rollere açar. Django bu API'yi kullanmaz ve tablo sahibi rolle bağlandığı için RLS'den
# etkilenmez. RLS açık + hiç policy yok = Data API üzerinden hiçbir satır okunamaz/yazılamaz.
TABLES_WITHOUT_RLS = """
    SELECT c.relname
    FROM pg_class c
    JOIN pg_namespace n ON n.oid = c.relnamespace
    WHERE n.nspname = 'public'
      AND c.relkind IN ('r', 'p')
      AND NOT c.relrowsecurity
    ORDER BY c.relname
"""


def enable_rls(using="default"):
    """public şemadaki RLS'si kapalı tüm tablolarda RLS'yi açar; açılan tabloları döner."""
    connection = connections[using]
    if connection.vendor != "postgresql":
        return []
    with connection.cursor() as cursor:
        cursor.execute(TABLES_WITHOUT_RLS)
        tables = [row[0] for row in cursor.fetchall()]
        for table in tables:
            cursor.execute(f"ALTER TABLE {connection.ops.quote_name(table)} ENABLE ROW LEVEL SECURITY")
    return tables


def enable_rls_after_migrate(sender, using="default", verbosity=1, **kwargs):
    """post_migrate: her migrate sonunda yeni tablolar da kapsansın."""
    tables = enable_rls(using)
    if tables and verbosity:
        print(f"RLS açıldı: {', '.join(tables)}")
