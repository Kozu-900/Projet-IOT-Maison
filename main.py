import time, network, json, dht, neopixel
from machine import Pin, PWM, SoftI2C
from umqtt.simple import MQTTClient

time.sleep(3)

class LCD1602:
    def __init__(self, i2c, addr=0x27):
        self.i2c, self.addr = i2c, addr
        for c in (0x33, 0x32, 0x28, 0x0C, 0x06, 0x01): self._w(c, 0); time.sleep_ms(3)
    def _w(self, d, m):
        for n in (d & 0xF0, (d << 4) & 0xF0):
            v = n | m | 0x08
            self.i2c.writeto(self.addr, bytes([v | 4])); time.sleep_us(200)
            self.i2c.writeto(self.addr, bytes([v & ~4])); time.sleep_us(200)
    def text(self, l1, l2=""):
        try:
            for reg, line in ((0x80, l1), (0xC0, l2)):
                self._w(reg, 0)
                for c in f"{line:<16}"[:16]: self._w(ord(c), 1)
        except: pass

WIFI_SSID, WIFI_PASS = "Kozu", "12444568888888"
BROKER, PREFIX = "broker.emqx.io", "romain_iot"
T_SENS, T_ST1, T_ST2 = f"{PREFIX}/esp1/sensors".encode(), f"{PREFIX}/esp1/status".encode(), f"{PREFIX}/esp2/status".encode()
T_CMD1, T_CMD2 = f"{PREFIX}/esp1/cmd".encode(), f"{PREFIX}/esp2/cmd".encode()

sensor_dht = dht.DHT11(Pin(17))
pir = Pin(14, Pin.IN, Pin.PULL_DOWN)
b_mq, b_pir, b_stop = Pin(16, Pin.IN), Pin(27, Pin.IN), Pin(26, Pin.IN)
r_mq, r_pir, r_stop = b_mq.value(), b_pir.value(), b_stop.value()
p_mq, p_pir, p_stop = r_mq, r_pir, r_stop

buz = PWM(Pin(25), freq=1000, duty=0)
lr, lg, lb = Pin(18, Pin.OUT), Pin(13, Pin.OUT), Pin(19, Pin.OUT)
ws = neopixel.NeoPixel(Pin(23), 1)

lcd, lcd_ok = None, False
try:
    i2c = SoftI2C(scl=Pin(33), sda=Pin(32), freq=400000)
    if 0x27 in i2c.scan(): lcd, lcd_ok = LCD1602(i2c), True
except: pass

melody = [587,587,0,587,698,784,880,0,880,784,698,587,523,587,0,587,659,698,784,880,880,1047,880,784,698,784,0]
tempo, vol, pitch, idx = 145, 85, 1000, 0
mq_on, pir_on, surv, alert, play1, dht_ok = True, True, False, False, False, False
t_val, h_val, last_m, c_step, cool, pir_t = None, None, False, 0, 0, 0
lcd_until, cl1, cl2, ws_fix = 0, "", "", None

def set_rgb(r, g, b):
    lr.value(bool(r)); lg.value(bool(g)); lb.value(bool(b))
    if ws_fix is None: ws[0] = (255 if r else 0, 255 if g else 0, 255 if b else 0); ws.write()

def afficher_lcd(l1, l2="", sec=2):
    global lcd_until, cl1, cl2
    cl1, cl2, lcd_until = str(l1), str(l2), time.ticks_add(time.ticks_ms(), int(sec * 1000))
    if lcd_ok: lcd.text(cl1, cl2)

def tone(f):
    if vol <= 0 or f <= 0: buz.duty(0); return
    sf = max(80, min(4000, int(f * (pitch / 1000.0)) // (2 if vol <= 25 and f >= 400 else 1)))
    buz.freq(sf); buz.duty(int(80 + (vol / 100.0) * 432))

def screen():
    if not lcd_ok or time.ticks_diff(lcd_until, time.ticks_ms()) > 0: return
    bz = "ON" if (alert or play1) else "OFF"
    if alert: lcd.text("! ALERTE INTRUS !", f"BUZ:{bz} {pitch}Hz")
    else: lcd.text(f"T:{t_val or '--'}C H:{h_val or '--'}%", f"SURV:{'ON' if surv else 'OFF'} BUZ:{bz}")

def pub_st(force=False):
    if not mq_on and not force: return
    try:
        client.publish(T_ST1, json.dumps({"online": True, "dht": dht_ok, "pir": pir_on, "mqtt_enabled": mq_on}))
        client.publish(T_ST2, json.dumps({"online": True, "buzzer": True, "rgb": True, "ws2812": True, "oled": lcd_ok, "alert": alert, "vol": vol, "tone": pitch}))
    except: pass

def stop_all(cd=4000):
    global alert, play1, cool
    alert = play1 = False; buz.duty(0); set_rgb(0, 0, 0); cool = time.ticks_add(time.ticks_ms(), cd)

def on_msg(topic, msg):
    global surv, alert, play1, melody, tempo, vol, pitch, idx, ws_fix
    try:
        d = json.loads(msg.decode())
        if "vol" in d: vol = max(0, min(100, int(d["vol"])))
        if "tone" in d: pitch = max(400, min(2500, int(d["tone"])))
        if ("vol" in d or "tone" in d) and (alert or play1): tone(melody[(idx - 1) % len(melody)])
        if "surveillance" in d:
            surv = bool(d["surveillance"])
            if not surv: stop_all(0)
            afficher_lcd("Surveillance :", "ACTIVEE" if surv else "DESACTIVEE")
        if "alert" in d:
            if d["alert"]: alert, play1, idx, ws_fix = True, False, 0, None
            else: stop_all()
        if "melody" in d and d["melody"]: melody, idx = [int(x) for x in d["melody"]], 0
        if "tempo" in d: tempo = max(60, min(800, int(d["tempo"])))
        if d.get("play_melody"): play1, idx = True, 0
        if d.get("stop_audio"): stop_all(0)
        if "lcd1" in d or "lcd2" in d: afficher_lcd(d.get("lcd1", ""), d.get("lcd2", ""), float(d.get("lcd_sec", 5)))
        if "rgb" in d and len(d["rgb"]) == 3:
            r, g, b = [max(0, min(255, int(v))) for v in d["rgb"]]
            ws_fix = None if (r == g == b == 0) else (r, g, b)
            ws[0] = (r, g, b); ws.write()
        screen(); pub_st()
    except: pass

wlan = network.WLAN(network.STA_IF)
wlan.active(False); time.sleep(0.5); wlan.active(True); wlan.connect(WIFI_SSID, WIFI_PASS)
for _ in range(50):
    if wlan.isconnected(): break
    time.sleep(0.3)

client = MQTTClient("esp32_r_" + str(time.ticks_ms()), BROKER, keepalive=30)
client.set_callback(on_msg); client.connect()
client.publish(T_CMD1, b"", retain=True); client.publish(T_CMD2, b"", retain=True)
time.sleep_ms(200); client.subscribe(T_CMD1); client.subscribe(T_CMD2)
stop_all(0); afficher_lcd("Systeme Pret !", "Alarme OFF"); screen(); pub_st()

t_send = t_dht = t_step = 0
while True:
    try:
        if mq_on: client.check_msg()
    except:
        try: client.connect(); client.subscribe(T_CMD1); client.subscribe(T_CMD2)
        except: pass

    cm, cp, cs = b_mq.value(), b_pir.value(), b_stop.value()
    if cm != r_mq and p_mq == r_mq: mq_on = not mq_on; afficher_lcd("MQTT :", "ON" if mq_on else "OFF"); pub_st(True); time.sleep_ms(200)
    if cp != r_pir and p_pir == r_pir: pir_on = not pir_on; afficher_lcd("PIR :", "ON" if pir_on else "OFF"); pub_st(); time.sleep_ms(200)
    if cs != r_stop and p_stop == r_stop: stop_all(5000); afficher_lcd("ALARME ARRETEE", "Par bouton"); pub_st(); time.sleep_ms(200)
    p_mq, p_pir, p_stop = cm, cp, cs

    now = time.ticks_ms()
    if pir_on and pir.value() == 1:
        pir_t = pir_t or now
        motion = time.ticks_diff(now, pir_t) >= 400
    else:
        pir_t, motion = 0, False

    if motion != last_m:
        last_m = motion
        if mq_on:
            try: client.publish(T_SENS, json.dumps({"temp": t_val, "hum": h_val, "motion": motion}))
            except: pass

    if motion and surv and not alert and time.ticks_diff(now, cool) > 0:
        alert, idx, ws_fix = True, 0, None; screen()
        if mq_on:
            try: client.publish(T_CMD2, json.dumps({"alert": True})); pub_st()
            except: pass

    if alert or play1:
        if time.ticks_diff(now, t_step) >= tempo:
            t_step = now
            if alert: c_step = (c_step + 1) % 3; set_rgb(c_step == 0, c_step == 1, c_step == 2)
            if play1 and not alert and idx >= len(melody): play1, idx = False, 0; buz.duty(0); screen()
            else: tone(melody[idx % len(melody)]); idx = (idx + 1) % (len(melody) if alert else 9999)
    else: buz.duty(0); set_rgb(0, 0, 0)

    if time.ticks_diff(now, t_dht) >= 2000:
        t_dht = now
        try: sensor_dht.measure(); t_val, h_val, dht_ok = sensor_dht.temperature(), sensor_dht.humidity(), True
        except: dht_ok = False
        screen()

    if time.ticks_diff(now, t_send) >= 1000:
        t_send = now
        if mq_on:
            pub_st()
            try: client.publish(T_SENS, json.dumps({"temp": t_val, "hum": h_val, "motion": motion}))
            except: pass
    time.sleep_ms(20)