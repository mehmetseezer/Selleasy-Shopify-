import requests
from bs4 import BeautifulSoup

# Hedef URL
url = "https://jdlautodesign.com/products/jdl-ft86-bash-bar/source"

# URL'ye istek gönder
response = requests.get(url)

# İstek başarılı mı kontrol et
if response.status_code == 200:
    # HTML içeriğini al
    html_content = response.text

    # BeautifulSoup ile parse et (opsiyonel)
    soup = BeautifulSoup(html_content, "html.parser")

    # Düzenlenmiş HTML'yi kaydet
    with open("output.html", "w", encoding="utf-8") as file:
        file.write(soup.prettify())

    print("HTML başarıyla kaydedildi.")
else:
    print(f"Hata oluştu. HTTP Durum Kodu: {response.status_code}")
