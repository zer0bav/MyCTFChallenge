# Python 3.9'un küçük boyutlu bir sürümünü temel imaj olarak kullan.
FROM python:3.9-slim

# Çalışma dizinini /app olarak belirle.
WORKDIR /app

# Uygulama bağımlılıklarını kopyala ve kur.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Bayrakların bulunduğu dizini oluştur.
RUN mkdir -p /flags

# flag2.txt dosyasını ana dizinden /flags/ dizinine kopyala.
# Bu, CTF'de dosya okuma (file inclusion) gibi zafiyetleri simüle eder.
COPY flag2.txt /flags/flag2.txt

# flag4.txt dosyasını ana dizinden /flags/ dizinine kopyala.
COPY flag4.txt /flags/flag4.txt


# Tüm uygulama dosyalarını kopyala.
COPY . .

# Flask uygulamasının çalışacağı varsayılan portu belirt.
EXPOSE 5000

# Uygulamayı çalıştır.
CMD ["python", "app.py"]
