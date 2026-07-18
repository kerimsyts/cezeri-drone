import time # Kodun içinde bekletme (uyutma) yapmak için kullanıyoruz.
from pymavlink import mavutil # Drone'un anladığı dil olan MAVLink paketlerini oluşturmamızı sağlar.
import paho.mqtt.client as mqtt # Arayüzümüzle internet üzerinden haberleşmek için MQTT postacımız.

# MQTT
MQTT_BROKER = "broker.hivemq.com" # Mesajların toplandığı ve dağıtıldığı ana sunucu (broker).
MQTT_PORT = 1883 # MQTT iletişiminin dünya standartlarındaki varsayılan port numarası.
MQTT_TOPIC = "cezeri/drone/komut" # Arayüzün mesaj gönderdiği ve bizim dinlediğimiz özel iletişim kanalı.

# Gerçek donanım seri port adresi (Bağlantı şekline göre değişebilir)
# USB ile bağlıysa genelde '/dev/ttyACM0' olur.
# Pinler (UART) ile bağlıysa '/dev/ttyS0' veya '/dev/serial0' olabilir.
REAL_CONNECTION_STRING = '/dev/ttyACM0' 
BAUD_RATE = 57600 # ArduPilot'un varsayılan telemetri haberleşme hızı

print(f"Drone baglantisi baslatiliyor: {REAL_CONNECTION_STRING}")
# Drone ile bağlantıyı kurarken baud hızını da ekliyoruz
drone = mavutil.mavlink_connection(REAL_CONNECTION_STRING, baud=BAUD_RATE)

# ArduPilot'tan gelecek Heartbeat sinyalini duyana kadar kodu burada bekletiyoruz.
drone.wait_heartbeat()
print("Drone baglantisi basarili. Heartbeat sinyali alindi.")

# --- KOMUT FONKSİYONLARI ---
def set_mode(mode_name):
    # ArduPilot'taki isimleri (örn: GUIDED), sistemin anladığı ID numaralarına çeviriyoruz.
    mode_id = drone.mode_mapping()[mode_name]
    # Drone'a hedef modu ayarlaması için MAVLink mesajı gönderiyoruz.
    drone.mav.set_mode_send(
        drone.target_system,
        mavutil.mavlink.MAV_MODE_FLAG_CUSTOM_MODE_ENABLED,
        mode_id
    )
    print(f"Ucus modu ayarlandi: {mode_name}")

def arm_drone():
    # Motorları aktif etmek (ARM) için uzun formatlı komut gönderiyoruz.
    # Buradaki 2. parametre olan '1', ARM işlemini (pervaneleri döndürmeyi) temsil eder.
    drone.mav.command_long_send(
        drone.target_system, drone.target_component, #Hangi cihaza gideceği, hangi bileşene gideceği (ardupilota gider)
        mavutil.mavlink.MAV_CMD_COMPONENT_ARM_DISARM, #ArduPilot'a komutun konu başlığını (ARM,DİSARM) belirtir
        0, 1, 0, 0, 0, 0, 0, 0
    )
    print("ARM komutu gonderiliyor...")

def disarm_drone():
    # Motorları kapatmak (DISARM) için ARM komutunun aynısını gönderiyoruz,
    # fakat 2. parametreyi '0' yaparak sistemi pasif (motorlar durmuş) hale getiriyoruz.
    drone.mav.command_long_send(
        drone.target_system, drone.target_component, 
        mavutil.mavlink.MAV_CMD_COMPONENT_ARM_DISARM, 
        0, 0, 0, 0, 0, 0, 0, 0
    )
    print("DISARM komutu gonderiliyor...")
def force_disarm_drone():
    # 2. Parametredeki 21196, ArduPilot'a her şeyi yoksay ve motorları durdur demesidir.
    drone.mav.command_long_send(
        drone.target_system, drone.target_component,
        mavutil.mavlink.MAV_CMD_COMPONENT_ARM_DISARM,
        0, 0, 21196, 0, 0, 0, 0, 0
    )
    print("FORCE DISARM KOMUTU GONDERILDI")
def takeoff_drone(altitude=10):
    # Bulunduğu konumdan dikey kalkış yapması için MAV_CMD_NAV_TAKEOFF komutu yolluyoruz.
    # En sondaki parametre (altitude) drone'un çıkacağı hedef yüksekliği belirtir.
    drone.mav.command_long_send(
        drone.target_system, drone.target_component,
        mavutil.mavlink.MAV_CMD_NAV_TAKEOFF, #Kalkış komutu olduğunu belirtir
        0, 0, 0, 0, 0, 0, 0, altitude
    )
    print(f"TAKEOFF komutu gonderiliyor. Hedef irtifa: {altitude}m")

def land_drone():
    # Drone'u güvenli bir hızda olduğu yere indiren komut.
    drone.mav.command_long_send(
        drone.target_system, drone.target_component,
        mavutil.mavlink.MAV_CMD_NAV_LAND, #İniş komutu olduğunu belirtir
        0, 0, 0, 0, 0, 0, 0, 0
    )
    print("LAND komutu gonderiliyor.")

def move_drone(dist_x, dist_y, dist_z):
    # Fonksiyonun ihtiyaç duyduğu tam 16 parametreyi sırasıyla gönderiyoruz
    drone.mav.send(
        mavutil.mavlink.MAVLink_set_position_target_local_ned_message(
            0,                     # time_boot_ms (0: önemsiz)
            drone.target_system,   # target_system
            drone.target_component,# target_component
            mavutil.mavlink.MAV_FRAME_BODY_OFFSET_NED, # Referans: Gövde
            int(0b0000111111111000), # Maske: Sadece konumu (x,y,z) dinle
            dist_x,                # X (m)
            dist_y,                # Y (m)
            -dist_z,               # Z (m) - (Yukarı doğru hareket için eksi)
            0, 0, 0,               # VX, VY, VZ (Hızlar - Maskeli)
            0, 0, 0,               # AFX, AFY, AFZ (İvmeler - Maskeli)
            0, 0                   # YAW, YAW_RATE (Dönüşler - Maskeli)
        )
    )
    print(f"MOVE komutu uygulandi: {dist_x}m, {dist_y}m, {dist_z}m")


# ACK DİNLEYİCİSİ
def wait_command_ack(expected_cmd_id, timeout=2):
    # ArduPilot'tan gelecek COMMAND_ACK mesajını havada arıyoruz. 
    # Sadece gönderdiğimiz emrin ID'sine sahip olan cevabı (condition) yakalıyoruz.
    msg = drone.recv_match(type='COMMAND_ACK', condition=f'COMMAND_ACK.command=={expected_cmd_id}', blocking=True, timeout=timeout)
    
    if msg is None:
        return "Zaman Asimi (Cevap Alinamadi)"
    elif msg.result == 0: 
        # 0 sayısı MAVLink standardında MAV_RESULT_ACCEPTED (Kabul Edildi) demektir.
        return "Komut Onaylandi"
    else:
        # Hangi komutun reddedildiğine bakıp ona göre mantıklı bir Türkçe açıklama yapıyoruz.
        if expected_cmd_id == 22: # 22 = TAKEOFF
            return "Reddedildi (Drone zaten havada veya motorlar ARM edilmedi.)"
        elif expected_cmd_id == 400: # 400 = ARM veya DISARM
            return "Reddedildi! (Drone su an havada veya ucus oncesi sensor (Pre-Arm) kontrolleri gecilemedi.)"
        else:
            return "Reddedildi"
# -----------------------------------------------------------


# MQTT DİNLEYİCİSİ
def on_connect(client, userdata, flags, rc):
    # Postacımız internetteki sunucuya bağlandığında otomatik olarak bu fonksiyon çalışır.
    print("MQTT Broker baglantisi saglandi. Dinleniyor")
    # İlgili kanala abone oluyoruz ki mesaj geldiğinde anında haberimiz olsun.
    client.subscribe(MQTT_TOPIC)

def on_message(client, userdata, msg):
    # Odaya mesaj düştüğünde bu fonksiyon otomatik tetiklenir.
    # Gelen elektrik/byte sinyalini bizim okuyabileceğimiz normal metne çeviriyoruz.
    command = msg.payload.decode('utf-8').strip()
    print(f"Alinan MQTT Komutu: {command}")
    
    # Gelen komuta göre bir santral gibi doğru fonksiyonu çağırıyoruz.
    if command == "ARM":
        set_mode("GUIDED") # Önce dışarıdan kontrole izin veren GUIDED moduna geçiyoruz.
        # Modun ArduPilot tarafından tamamen işlenip onaylanması için motorları açmadan önce 1 saniye bekliyoruz.
        time.sleep(1) 
        
        # KUTUYU TEMİZLEME (FLUSH) İŞLEMİ
        # Yeni emri vermeden hemen önce, kutudaki eski onayları (varsa) çöpe atıyoruz
        while drone.recv_match(type='COMMAND_ACK', blocking=False):
            pass
            
        arm_drone()
        
        # GERÇEK DURUM KONTROLÜ (ARM ID: 400)
        sonuc = wait_command_ack(400)
        print(f"ARM Komutu Sonucu: {sonuc}")
         
    elif command == "DISARM":
        # KUTUYU TEMİZLEME (FLUSH) İŞLEMİ
        while drone.recv_match(type='COMMAND_ACK', blocking=False):
            pass
        
        disarm_drone()
        
        # GERÇEK DURUM KONTROLÜ
        # 400 sayısı MAV_CMD_COMPONENT_ARM_DISARM komutunun id'sidir.
        # ArduPilot'un vereceği yanıtı 2 saniye boyunca dinleyip sonucu öğreniyoruz.
        sonuc = wait_command_ack(400)
        print(f"DISARM Komutu Sonucu: {sonuc}")
        
    elif command == "FORCE_DISARM":
        # Acil durumda bekleme yapmadan önce kutuyu temizliyoruz
        while drone.recv_match(type='COMMAND_ACK', blocking=False):
            pass
            
        force_disarm_drone()
        
        # Sonucu hızlıca kontrol ediyoruz (Yine 400 numaralı ARM/DISARM ID'si ile)
        sonuc = wait_command_ack(400)
        print(f"FORCE DISARM Sonucu: {sonuc}")

    elif command == "TAKEOFF":
        # KUTUYU TEMİZLEME (FLUSH) İŞLEMİ
        while drone.recv_match(type='COMMAND_ACK', blocking=False):
            pass
            
        takeoff_drone(10)  
        
        # GERÇEK DURUM KONTROLÜ (TAKEOFF ID: 22)
        # 22 sayısı MAV_CMD_NAV_TAKEOFF komutunun kimlik numarasıdır.
        sonuc = wait_command_ack(22)
        print(f"TAKEOFF Komutu Sonucu: {sonuc}")
        
    elif command == "LAND":
        # KUTUYU TEMİZLEME (FLUSH) İŞLEMİ
        while drone.recv_match(type='COMMAND_ACK', blocking=False):
            pass
            
        land_drone() 
        
        # GERÇEK DURUM KONTROLÜ (LAND ID: 21)
        # 21 sayısı MAV_CMD_NAV_LAND komutunun kimlik numarasıdır.
        sonuc = wait_command_ack(21)
        print(f"LAND Komutu Sonucu: {sonuc}")

    elif command.startswith("MOVE:"):
        try:
            # "MOVE:2,3,8" -> "2,3,8"
            coords = command.split(":")[1] 
            x, y, z = map(float, coords.split(",")) #Gelen xyz değerlerini bitlere dönüştürür.
            
            # KUTUYU TEMİZLEME
            while drone.recv_match(blocking=False):
                pass
            
            
            # İRTİFA (YÜKSEKLİK) SORGUSU
            # ArduPilot'tan anlık konum mesajını (GLOBAL_POSITION_INT) isteme.
            konum_mesaji = drone.recv_match(type='GLOBAL_POSITION_INT', blocking=True, timeout=1)
            
            # relative_alt bize milimetre cinsinden yerden yüksekliği verir. Mesaj gelmezse 0 kabul ediyoruz.
            irtifa_mm = konum_mesaji.relative_alt if konum_mesaji else 0
            
            if not drone.motors_armed():
                print("MOVE Reddedildi: Motorlar ARM degil")
            elif irtifa_mm < 500: # 500 milimetre = 0.5 metre. (Drone yerde sayılır)
                print(f"MOVE Reddedildi: Drone yerde")
            else:
                set_mode("GUIDED")
                move_drone(x, y, z)
                
        except Exception as e:
            print(f"HATA: MOVE formati hatasi. Mesaj: {command}, Hata detayi: {e}")
    else:
        print(f"Bilinmeyen komut geldi: {command}")

# ANA ÇALIŞMA DÖNGÜSÜ
# Kendimize MQTT kütüphanesinden bir postacı nesnesi yaratıyoruz.
client = mqtt.Client()

# Postacıya, sunucuya bağlanınca ve mesaj gelince hangi fonksiyonları çalıştıracağını öğretiyoruz.
client.on_connect = on_connect
client.on_message = on_message

print("MQTT Broker'a baglaniliyor")
# Broker adresine standart port (1883) üzerinden bağlanıyoruz. 60, zaman aşımı (timeout) süresidir.
client.connect(MQTT_BROKER, MQTT_PORT, 60)

# Kodu sonsuz bir dinleme döngüsüne sokuyoruz. Biz programı kapatana kadar yeni mesajları bekler.
client.loop_forever()