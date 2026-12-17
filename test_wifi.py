import network, time

SSID = "Kozu"
PASS = "12444568888888"

wlan = network.WLAN(network.STA_IF)
wlan.active(False)
time.sleep(0.5)
wlan.active(True)
wlan.config(pm=0)

wlan.connect(SSID, PASS)
for _ in range(50):
    if wlan.isconnected():
        print("OK IP :", wlan.ifconfig()[0])
        break
    time.sleep(0.5)
else:
    print("Échec connexion, statut :", wlan.status())