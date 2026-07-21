# İTÜ Cezeri Drone Kontrol Projesi 

Bu proje, Windows tabanlı bir Yer Kontrol İstasyonu (GUI) ile Raspberry Pi ve Cube Orange donanımlı bir drone arasında MQTT protokolü üzerinden haberleşmeyi sağlayan kontrol ve telemetri sistemidir.

## Özellikler
- Yer istasyonu (GUI) ile drone arasında MQTT (HiveMQ) üzerinden internet/ağ tabanlı haberleşme.
- Raspberry Pi ve Otopilot (Cube Orange) arasında PyMavlink ile seri haberleşme köprüsü.
- Simülasyon ve gerçek uçuş donanımı uyumluluğu.

## Kurulum
Projeyi bilgisayarınıza veya Raspberry Pi'ye indirin ve dosya konumuna gidin:
```bash
   git clone [https://github.com/kerimsyts/cezeri-drone.git](https://github.com/kerimsyts/cezeri-drone.git)
   
   cd cezeri-drone
   ```
   Gerekli Python kütüphanelerini yükleyin:
```bash
   pip install -r requirements.txt
```
## Çalıştırma 
Cube Orange uçuş kontrolcüsünü USB kablo ile Raspberry Pi'ye bağlayın ve gücünü açın.

Raspberry Pi ile Cube Orange arasındaki haberleşmeyi sağlayacak rpi_bridge.py kodunu çalıştırın.
```bash
python3 rpi_bridge.py 
```
(Bağlantı başarılı olduğunda ekranda "Drone baglantisi basarili." yazısı görünmelidir.) 


Kontrol Arayüzünü (GUI) çalıştırmak için ayrı bir terminal açın. Yeni terminalde tekrar indirdiğiniz dosyanın konumuna gidin.
```bash
cd cezeri-drone
```
Arayüzü (GUI) başlatın.
```bash
python main.py
```
## Desteklenen Komutlar
ARM: Uçuş öncesi kontrolleri yapar ve motorları döndürmeye başlar.

DISARM / FORCE_DISARM: Motorları güvenli bir şekilde kapatır / Acil durumda anında kapatır.

TAKEOFF: Drone'u belirtilen irtifaya dikey olarak kaldırır.

LAND: Drone'u bulunduğu noktaya güvenli şekilde indirir.

MOVE:X,Y,Z: Drone'a yönelim komutu verir (Örn: İleri, Sağa, Yukarı).


Erişim İzni: Eğer rpi_bridge.py dosyasını çalıştırırken "Permission Denied" hatası alırsanız, Linux'un USB portunuza erişimine izin vermek için kodu çalıştırmadan önce aşağıdaki komutu girin.
```bash
 sudo chmod a+rw /dev/ttyACM0
```
Simülasyon Notu: Proje simülasyon (SITL) ortamında test edilecekse rpi_bridge.py dosyası içindeki bağlantı adresi /dev/ttyACM0 yerine udpin:0.0.0.0:14550 olarak güncellenmelidir.
